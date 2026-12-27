"""The battery ledger (app/battery.py), pinned against Dell's figures typed
out a second time. Nothing here reads the value it is checking: each current
is recomputed from 750 mAh and the hours.

The spec for this twin (DCI-267) gave these figures; the tests pin them
beside the recomputed ones so a change to either shows.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from app import battery
from app.catalog import CATALOG
from app.engine import cost_rows, day_row, ledger, mode_rows, quick_charge_rows
from app.main import app as api
from app.usecases import USE_CASES

CAP = 750.0
HOURS = {"listen-off": 80.0, "listen-on": 60.0, "talk-off": 28.0, "talk-on": 26.0}

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "day_fixture.json"


def test_published_is_what_dells_page_says():
    p = battery.PUBLISHED
    assert p.capacity_mah == CAP
    assert (p.listen_anc_off_h, p.listen_anc_on_h, p.talk_anc_off_h, p.talk_anc_on_h) == (80, 60, 28, 26)
    assert (p.fast_charge_min, p.fast_charge_listen_h, p.charging_w) == (15, 12, 2.5)
    assert p.price == "$359.99" and p.warranty_years == 3
    assert "busy light and ANC off mode" in battery.FOOTNOTE_FAST_CHARGE
    assert "busy light and ANC off mode" in battery.FOOTNOTE_RUN_TIME


def test_every_current_is_capacity_over_hours():
    got = battery.currents()
    assert set(got) == set(HOURS)
    for mode, hours in HOURS.items():
        assert got[mode] == pytest.approx(CAP / hours, rel=1e-12), mode


def test_the_four_currents_are_the_specs():
    got = battery.currents()
    assert [round(got[m], 2) for m in ("listen-off", "listen-on", "talk-off", "talk-on")] == [9.38, 12.5, 26.79, 28.85]


def test_anc_costs_3_125_ma_while_listening():
    f = battery.feature_costs()
    assert f.anc_listening == pytest.approx(3.125, abs=1e-12)
    assert f.anc_listening == pytest.approx(CAP / 60 - CAP / 80)


def test_a_call_costs_16_to_17_ma_more_than_listening():
    f = battery.feature_costs()
    assert f.call_over_listening_anc_off == pytest.approx(CAP / 28 - CAP / 80)
    assert f.call_over_listening_anc_on == pytest.approx(CAP / 26 - CAP / 60)
    assert round(f.call_over_listening_anc_off, 1) == 17.4
    assert round(f.call_over_listening_anc_on, 1) == 16.3
    # The call costs several times what ANC does.
    assert f.call_over_listening_anc_on > 5 * f.anc_listening


def test_anc_during_calls_lies_between_1_0_and_3_1_ma_with_rounded_hours():
    f = battery.feature_costs()
    assert f.anc_talk == pytest.approx(CAP / 26 - CAP / 28)
    assert round(f.anc_talk, 2) == 2.06
    low = CAP / 26.5 - CAP / 27.5
    high = CAP / 25.5 - CAP / 28.5
    assert f.anc_talk_range.low == pytest.approx(low) and f.anc_talk_range.high == pytest.approx(high)
    assert (round(low, 1), round(high, 1)) == (1.0, 3.1)
    assert f.anc_talk_range.low < f.anc_talk < f.anc_talk_range.high


def test_the_two_anc_costs_agree_within_rounding_and_the_twin_says_only_that():
    f = battery.feature_costs()
    assert f.anc_costs_agree_within_rounding
    assert f.anc_listening_range.low < f.anc_talk_range.high  # the ranges overlap
    served = json.dumps(TestClient(api).get("/api/day").json()) + json.dumps(
        [c.model_dump() for c in CATALOG]
    )
    assert "consistent within rounding" in served
    assert "does not claim" in served
    # Wherever the idea is put into words, it is denied in the same sentence.
    hits = 0
    for sentence in re.split(r"(?<=[.:;]) ", served):
        if re.search(r"cheaper on (a )?calls?|costs? less on a call", sentence):
            hits += 1
            assert " not " in sentence, sentence
    assert hits >= 2


def test_quick_charge_is_112_5_mah_at_450_ma():
    q = battery.quick_charge()
    assert q.anc is False
    assert q.mah == pytest.approx(12 * CAP / 80) == pytest.approx(112.5)
    assert q.charge_ma == pytest.approx(112.5 / 0.25) == pytest.approx(450.0)
    assert q.share_of_pack == pytest.approx(0.15)


def test_quick_charge_efficiency_is_about_67_percent_at_the_assumed_3_7_v():
    assert battery.CELL_VOLTS == 3.7
    eff = battery.quick_charge_efficiency()
    assert eff == pytest.approx(0.45 * 3.7 / 2.5)
    assert round(100 * eff) == 67
    # The other reading of Dell's line, which the footnote rules out.
    assert round(100 * battery.quick_charge_efficiency(anc=True)) == 89
    # The efficiency moves with the assumed voltage; the charge does not.
    assert battery.quick_charge(volts=3.85).mah == battery.quick_charge().mah
    assert battery.quick_charge(volts=3.85).efficiency > eff


def test_the_voltage_is_labelled_an_estimate_wherever_it_is_served():
    body = TestClient(api).get("/api/day").json()
    assert any(e["id"] == "cell_volts" and e["value"] == 3.7 for e in body["ledger"]["estimates"])
    assert "3.7 V" in body["ledger"]["quickChargeNote"] and "estimate" in body["ledger"]["quickChargeNote"]
    volts = next(f for f in body["figures"] if f["id"] == "cell-volts")
    assert volts["basis"] == "assumed"
    assert next(f for f in body["figures"] if f["id"] == "quick-efficiency")["basis"] == "assumed"
    for level in (1, 2, 3, 4, 5):
        for s in TestClient(api).get(f"/api/day?level={level}").json()["trace"]:
            text = s["description"]
            if re.search(r"(?<![\d.])3\.7 (V|volts)", text):
                assert "assum" in text or "estimate" in text, (level, s["step"])


def test_the_day_table_is_the_specs_three_rows():
    rows = battery.day_table()
    assert [r.calls_h for r in rows] == [2, 4, 6]
    assert [round(r.mah, 1) for r in rows] == [132.7, 165.4, 198.1]
    assert [round(r.days_per_charge, 1) for r in rows] == [5.7, 4.5, 3.8]
    for r in rows:
        want = r.calls_h * CAP / 26 + (8 - r.calls_h) * CAP / 60
        assert r.mah == pytest.approx(want)
        assert r.days_per_charge == pytest.approx(CAP / want)


def test_the_four_hour_day_uses_165_4_mah_and_the_catalog_says_4_5_days():
    d = battery.day(4)
    assert round(d.mah, 1) == 165.4 and round(d.days_per_charge, 1) == 4.5
    option = next(o for c in CATALOG for o in c.options if o.id == "assumed-day")
    assert "165.4 mAh" in option.name and "4.5 days" in option.name
    assert "estimate" in option.details


def test_more_calls_never_lengthen_a_charge_and_anc_never_does():
    last = float("inf")
    for tenths in range(0, 81):
        days = battery.day(tenths / 10).days_per_charge
        assert days < last
        last = days
    for calls in (0, 2, 4, 8):
        assert battery.day(calls, anc=True).mah > battery.day(calls, anc=False).mah


def test_a_day_cannot_hold_more_calls_than_hours():
    with pytest.raises(ValueError):
        battery.day(9, hours=8)
    with pytest.raises(ValueError):
        battery.day(-1)
    client = TestClient(api)
    assert client.get("/api/plan?calls_h=9&hours=8").status_code == 422
    assert client.get("/api/plan?hours=0").status_code == 422
    assert client.get("/api/plan?hours=17").status_code == 422


def test_the_plan_endpoint_answers_the_default_day():
    body = TestClient(api).get("/api/plan").json()
    r = body["result"]
    assert (r["callsH"], r["hours"], r["anc"]) == (4, 8, True)
    assert r["mah"] == pytest.approx(165.384615, abs=1e-6)
    assert r["daysPerCharge"] == pytest.approx(4.534884, abs=1e-6)
    assert body["quickChargeMah"] == 112.5 and body["capacityMah"] == 750
    assert "estimate" in body["assumption"]
    quiet = TestClient(api).get("/api/plan?calls_h=0&anc=false").json()["result"]
    assert quiet["mah"] == pytest.approx(8 * CAP / 80)


def test_use_case_outcomes_are_the_ledgers():
    by_id = {u.id: u for u in USE_CASES}
    for uid, calls in (("half-on-calls", 4), ("calls-all-day", 8), ("mostly-focus", 2)):
        d = battery.day(calls)
        out = {s.label: s.value for s in by_id[uid].outcomes}
        used = out["Charge used a day (Dell's currents, assumed day)"]
        assert used == f"About {d.mah:.1f} mAh, {100 * d.share_of_pack:.0f} % of the pack"
        days = out["Days per charge (estimate)"]
        assert days in (f"About {d.days_per_charge:.1f}", f"About {d.days_per_charge:.2f}")
        share = out["Share of a day the 15-minute charge returns (estimate)"]
        assert share == f"About {100 * d.quick_charge_share_of_day:.0f} %"


def test_the_served_tables_are_the_modules():
    body = TestClient(api).get("/api/day").json()["ledger"]
    assert [m["hours"] for m in body["modes"]] == [80, 60, 28, 26]
    assert [m["currentMa"] for m in body["modes"]] == [m.current_ma for m in mode_rows()]
    for m in body["modes"]:
        assert m["currentLowMa"] < m["currentMa"] < m["currentHighMa"]
    assert [c["id"] for c in body["costs"]] == [c.id for c in cost_rows()]
    assert [q["dells"] for q in body["quickCharge"]] == [True, False]
    assert [q.mah for q in quick_charge_rows()] == [112.5, 150.0]
    assert [d["callsH"] for d in body["days"]] == [2, 4, 6]
    assert [r["id"] for r in body["line"]] == ["wl7024", "wl527"]
    assert {e["id"] for e in body["estimates"]} == set(battery.ESTIMATES)


def test_the_comparison_row_is_the_wl527_page_and_the_currents_follow():
    wl527 = next(s for s in battery.LINE if s.id == "wl527")
    assert (wl527.capacity_mah, wl527.listen_anc_off_h, wl527.listen_anc_on_h) == (750, 95, 60)
    assert (wl527.talk_anc_off_h, wl527.talk_anc_on_h) == (55, 35)
    c = battery.sibling_currents(wl527)
    assert round(c["talk-on"], 1) == 21.4 and round(c["listen-on"], 1) == 12.5
    mine = battery.sibling_currents(battery.LINE[0])
    assert mine == pytest.approx(battery.currents())
    assert "21.4 mA" in battery.LINE_NOTE and "28.8 mA" in battery.LINE_NOTE
    assert "does not guess" in battery.LINE_NOTE


def test_every_estimate_has_a_unit_and_a_reason():
    for key, e in battery.ESTIMATES.items():
        assert e["unit"] and len(e["why"]) > 30, key
    assert set(battery.ESTIMATES) == {
        "cell_volts", "day_hours", "rounding_half_width_h", "flat_fast_charge", "off_draw_ma",
    }


def test_the_module_is_pure_and_keeps_its_arithmetic_local():
    """No IO, no clock, no randomness, and no import from twinkit's shared
    battery modules: this twin needs only division."""
    tree = ast.parse(pathlib.Path(battery.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "typing"}, imported


def test_the_frontend_fixture_is_current():
    """frontend/src/dayPlan.ts repeats ``battery.day`` so the planner
    answers on the static site; ``npm test`` holds it to this fixture."""
    rows = []
    for hours in (4.0, 8.0, 10.0):
        for calls in (0.0, 1.5, 4.0):
            for anc in (True, False):
                rows.append(day_row(battery.day(calls, anc=anc, hours=hours)).model_dump(by_alias=True))
    p = battery.PUBLISHED
    want = {
        "published": {
            "capacityMah": p.capacity_mah,
            "listenAncOffH": p.listen_anc_off_h,
            "listenAncOnH": p.listen_anc_on_h,
            "talkAncOffH": p.talk_anc_off_h,
            "talkAncOnH": p.talk_anc_on_h,
            "quickChargeMah": battery.quick_charge().mah,
        },
        "rows": rows,
    }
    text = json.dumps(want, indent=1) + "\n"
    if not FIXTURE.exists() or FIXTURE.read_text() != text:
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(text)
        pytest.fail("frontend/test/day_fixture.json was out of date and has been rewritten; run again")
    assert len(ledger().days) == 3
