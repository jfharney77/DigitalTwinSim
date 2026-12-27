"""The pack ledger (``app/pack.py``): Dell's figures divided, the twin's fade
rule, the planner and the second estimate. The spec's pinned figures are here
with the values the arithmetic actually gives."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import pack
from app.catalog import CATALOG
from app.leveling import LEVELS
from app.main import app
from app.usecases import USE_CASES
from twinkit import battery_aging as BA
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "plan_fixture.json"
#: The cases the frontend's mirror of the sums is held to.
CASES = [
    ("wl527", 20, 20, "on"), ("wl527", 40, 0, "on"), ("wl527", 0, 40, "off"), ("wl527", 5, 10, "on"),
    ("wl527", 20, 20, "off"), ("wl327", 20, 20, "on"), ("wl327", 40, 0, "on"), ("wl5024", 20, 20, "on"),
    ("wl5024", 0, 0, "off"), ("wl527", 80, 80, "on"), ("wl527", 12.5, 7.25, "off"),
]


def test_module_is_pure():
    assert_engine_is_pure(pack)


# --- Dell's figures, divided ----------------------------------------------------


@pytest.mark.parametrize("headset, mah, hours, ma", [
    ("wl327", 500, 75, 6.7),
    ("wl527", 750, 95, 7.9),
    ("wl727", 750, 115, 6.5),
    ("wl5024", 750, 78, 9.6),
])
def test_the_four_listening_currents_of_the_spec(headset, mah, hours, ma):
    h = pack.BY_ID[headset]
    assert (h.capacity_mah, h.listen_anc_off_h) == (mah, hours)
    assert round(pack.current_ma(h.capacity_mah, h.listen_anc_off_h), 1) == ma


def test_the_wl527s_four_currents():
    h = pack.BY_ID["wl527"]
    got = [round(pack.current_ma(750, x), 2) for x in
           (h.listen_anc_off_h, h.listen_anc_on_h, h.talk_anc_off_h, h.talk_anc_on_h)]
    assert got == [7.89, 12.5, 13.64, 21.43]


def test_the_wl527_draws_about_18_percent_less_than_the_wl5024_when_listening():
    new, old = pack.BY_ID["wl527"], pack.BY_ID["wl5024"]
    assert new.capacity_mah == old.capacity_mah
    ratio = pack.current_ma(750, new.listen_anc_off_h) / pack.current_ma(750, old.listen_anc_off_h)
    assert 1 - ratio == pytest.approx(0.179, abs=0.001)


def test_every_row_cites_a_dell_page_and_the_read_date():
    rows = pack.line_rows()
    assert [r.id for r in rows] == ["wl327", "wl527", "wl727", "wl5024"]
    for r in rows:
        assert r.read_on == "2026-12-18"
        assert r.source and ("dell.com" in r.source_url or "delltechnologies.com" in r.source_url)
        for t in r.run_times:
            if t.hours is None:
                assert t.current_ma is None and t.note == "Not published"
            else:
                assert t.current_ma == round(r.capacity_mah / t.hours, 2)
    by_id = {r.id: r for r in rows}
    assert [r.replaceable for r in rows] == [True, True, True, False]
    assert "Announced" in by_id["wl727"].status and not by_id["wl727"].plannable
    assert "no battery" in by_id["wl5024"].replaceable_note


def test_sources_json_records_each_page_as_read_today():
    path = Path(__file__).resolve().parents[2] / "sources.json"
    entries = {e["url"]: e for e in json.loads(path.read_text())}
    for h in pack.LINE:
        e = entries[h.source_url]
        assert e["howRead"] == "opened" and e["dateAccessed"] == pack.READ_ON, h.id
        assert e["supports"]


# --- the fade rule (assumed) -------------------------------------------------------


def test_the_default_week_under_dells_talk_time():
    """The spec borrowed a 25 mA call current and got 0.66 Ah a week and 46
    cycles a year. Dell publishes the talk time, and with ANC on the figures
    come out close: 0.68 Ah, 47 cycles, 4.6 years."""
    p = pack.plan()
    assert (p.talk_ma, p.listen_ma) == (pytest.approx(21.4286, abs=1e-4), 12.5)
    assert p.week_mah == pytest.approx(678.57, abs=0.01)
    assert p.cycles_per_week == pytest.approx(0.905, abs=0.001)
    assert p.cycles_per_year == pytest.approx(47.05, abs=0.01)
    assert p.cycle_fade_pct_per_year == pytest.approx(1.882, abs=0.001)
    assert p.calendar_fade_pct_per_year == 2.5
    assert p.years_to_end == pytest.approx(4.564, abs=0.001)
    assert round(p.years_to_end, 1) == 4.6
    assert p.calendar_share == pytest.approx(0.571, abs=0.001)
    assert p.outlives_warranty and p.capacity_at_warranty_pct == pytest.approx(86.85, abs=0.01)
    assert p.listen_anc_off_h_at_end == 76.0


def test_forty_hours_of_calls_brings_eighty_percent_forward():
    """The spec's acceptance criterion, with the value Dell's talk time gives:
    about 4.1 years, not the spec's 3.8 (which rested on 25 mA)."""
    office, calls = pack.plan(), pack.plan("wl527", 40, 0, "on")
    assert calls.years_to_end < office.years_to_end
    assert calls.years_to_end == pytest.approx(4.101, abs=0.001)
    assert calls.cycle_fade_pct_per_year == pytest.approx(2.377, abs=0.001)
    assert calls.week_mah == pytest.approx(857.14, abs=0.01)


def test_the_specs_own_figures_follow_from_its_borrowed_call_current():
    """With the spec's 25 mA the rule reproduces 0.66 Ah, 46 cycles, 4.6 and
    3.8 years: the difference from the spec is the input, not the arithmetic."""
    listen = pack.current_ma(750, 95)
    week = pack.weekly_mah(20, 20, 25.0, listen)
    cpy = pack.cycles_per_year(week, 750)
    assert week == pytest.approx(658, abs=0.5)
    assert cpy == pytest.approx(45.6, abs=0.05)
    assert pack.years_to(0.80, cpy) == pytest.approx(4.63, abs=0.01)
    heavy = pack.cycles_per_year(pack.weekly_mah(40, 0, 25.0, listen), 750)
    assert pack.years_to(0.80, heavy) == pytest.approx(3.79, abs=0.01)


def test_anc_off_makes_the_same_week_lighter():
    on, off = pack.plan(anc="on"), pack.plan(anc="off")
    assert off.week_mah == pytest.approx(430.6, abs=0.1)
    assert off.years_to_end == pytest.approx(5.414, abs=0.001)
    assert off.years_to_end > on.years_to_end


def test_the_smaller_pack_cycles_more_on_the_same_week():
    small, big = pack.plan("wl327"), pack.plan("wl527")
    assert small.cycles_per_year == pytest.approx(75.11, abs=0.01)
    assert small.cycles_per_year > big.cycles_per_year
    assert small.years_to_end == pytest.approx(3.633, abs=0.001)
    assert small.years_to_end < big.years_to_end


def test_an_unused_pack_still_ages():
    idle = pack.plan("wl527", 0, 0, "on")
    assert idle.cycles_per_year == 0 and idle.calendar_share == 1
    assert idle.years_to_end == pytest.approx(8.0)


def test_more_use_never_lengthens_the_packs_life():
    last = None
    for call_h in range(0, 81, 5):
        years = pack.plan("wl527", call_h, 20, "on").years_to_end
        assert last is None or years < last
        last = years


def test_capacity_after_and_years_to_agree():
    cpy = pack.plan().cycles_per_year
    assert pack.capacity_after(pack.years_to(0.8, cpy), cpy) == pytest.approx(0.8)
    assert pack.capacity_after(0, cpy) == 1
    assert pack.capacity_after(1000, cpy) == 0


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        pack.weekly_mah(-1, 0, 10, 10)
    with pytest.raises(ValueError):
        pack.hours_for(pack.BY_ID["wl727"], "on")
    with pytest.raises(ValueError):
        pack.hours_for(pack.BY_ID["wl527"], "auto")
    with pytest.raises(ValueError):
        pack.years_to(1.0, 40)
    with pytest.raises(KeyError):
        pack.plan("wl9999")


def test_a_pool_of_200_uses_about_44_packs_a_year():
    p = pack.plan()
    assert 2 * p.packs_per_100_per_year == pytest.approx(43.8, abs=0.05)


def test_the_use_cases_quote_the_planner():
    by_id = {u.id: {s.label: s.value for s in u.outcomes} for u in USE_CASES}
    office, calls = pack.plan(), pack.plan("wl527", 40, 0, "on")
    assert by_id["office-week"]["Years to 80 % (estimate)"] == f"About {office.years_to_end:.1f}"
    assert by_id["office-week"]["Full cycles a year (estimate)"] == f"About {office.cycles_per_year:.0f}"
    assert by_id["contact-centre-seat"]["Years to 80 % (estimate)"] == f"About {calls.years_to_end:.1f}"
    assert by_id["contact-centre-seat"]["Full cycles a year (estimate)"] == f"About {calls.cycles_per_year:.0f}"
    pool = by_id["it-pool"]["Packs a year for 200 headsets, steady state (estimate)"]
    assert pool == f"About {2 * office.packs_per_100_per_year:.0f}"


def test_the_catalog_quotes_the_wl327_on_the_default_week():
    line = next(c for c in CATALOG if c.id == "line")
    wl327 = next(o for o in line.options if o.id == "wl327")
    p = pack.plan("wl327")
    assert f"about {p.cycles_per_year:.0f} cycles a year" in wl327.details
    assert f"about {p.years_to_end:.1f} years" in wl327.details


# --- the second estimate (the shared model) ---------------------------------------


@pytest.mark.parametrize("rest_id, soc", [("mid", 60.0), ("full", 100.0)])
@pytest.mark.parametrize("cycles_a_week", [0.905, 1.143, 0.31])
def test_the_coefficients_reproduce_the_shared_model(rest_id, soc, cycles_a_week):
    """Closed form from two coefficients against ``battery_aging.age`` run day
    by day: the same years to 80 % within a day or two."""
    day = [BA.Segment(24.0, soc, pack.SECOND_TEMP_C, cycles_a_week / 7, pack.SECOND_DOD, pack.SECOND_MEAN_SOC)]
    stepped = BA.age(day, 365).years_to_80
    closed = pack.second_years_to_end(cycles_a_week / 7 * 365, rest_id)
    assert closed == pytest.approx(stepped, abs=0.01)


def test_the_second_estimate_brackets_the_linear_rule_on_the_default_week():
    cpy = pack.plan().cycles_per_year
    mid, full = pack.second_years_to_end(cpy, "mid"), pack.second_years_to_end(cpy, "full")
    assert mid == pytest.approx(4.61, abs=0.02)
    assert full == pytest.approx(3.30, abs=0.02)
    assert full < pack.plan().years_to_end < mid


def test_the_second_estimate_says_its_constants_are_unchecked():
    s = pack.second_estimate()
    assert "NOT checked" in s.note and BA.DEFAULT_MODEL.estimated
    assert (s.z_cal, s.z_cyc) == (0.75, 0.5)


def test_with_no_use_the_second_estimate_is_its_calendar_term_alone():
    s = pack.second_estimate()
    mid = next(r for r in s.rests if r.id == "mid")
    want = (0.20 / mid.cal_coef) ** (1 / 0.75) / 365
    assert pack.second_years_to_end(0.0, "mid") == pytest.approx(want, rel=1e-6)
    assert 10 < want < 14


# --- the endpoint ------------------------------------------------------------------


def test_the_endpoint_answers_for_a_week_and_refuses_what_dell_does_not_publish():
    body = client.get("/api/plan?headset=wl527&call_h=40&listen_h=0&anc=on").json()
    assert body["result"]["yearsToEnd"] == pytest.approx(4.101, abs=0.001)
    assert [h["id"] for h in body["headsets"]] == ["wl327", "wl527", "wl5024"]
    assert [h["replaceable"] for h in body["headsets"]] == [True, True, False]
    assert (body["cycleFadePerCycle"], body["calendarFadePerYear"], body["endOfLife"]) == (0.0004, 0.025, 0.8)
    assert client.get("/api/plan?headset=wl727").status_code == 404
    assert client.get("/api/plan?headset=nope").status_code == 404
    assert client.get("/api/plan?call_h=-1").status_code == 422
    assert client.get("/api/plan?anc=auto").status_code == 422
    assert client.get("/api/plan?listen_h=500").status_code == 422


def test_the_default_plan_is_the_trace():
    plan = client.get("/api/plan").json()["result"]
    trace = client.get("/api/pack").json()["trace"]
    faded = next(s for s in trace if s["phase"] == "faded")
    assert faded["packYears"] == pytest.approx(plan["yearsToEnd"], abs=1e-3)
    assert faded["cyclesUsed"] == pytest.approx(plan["cyclesAtEnd"], abs=0.01)


def test_the_planner_prose_is_leveled_and_says_whose_numbers():
    seen = {}
    for level in LEVELS:
        body = client.get(f"/api/plan?level={level}").json()
        seen[level] = (body["intro"], body["assumption"], body["secondNote"], body["sealedNote"])
        assert "not Dell's" in body["assumption"] or "Not Dell's" in body["assumption"]
    assert len(set(seen.values())) == 5


def test_every_preset_is_a_week_the_planner_runs():
    body = client.get("/api/plan").json()
    assert body["presets"][0]["id"] == "office"
    for preset in body["presets"]:
        r = client.get(
            f"/api/plan?headset={preset['headset']}&call_h={preset['callH']}"
            f"&listen_h={preset['listenH']}&anc={preset['anc']}"
        )
        assert r.status_code == 200


def test_the_frontend_fixture_is_this_module():
    """``frontend/test/packPlan.test.ts`` holds the page's copy of the sums to
    these rows. Regenerate with PACK_WRITE_FIXTURE=1 after an intended change."""
    import os

    s = pack.second_estimate()
    rows = []
    for headset, call_h, listen_h, anc in CASES:
        p = pack.plan(headset, call_h, listen_h, anc).model_dump(by_alias=True)
        p["second"] = {r.id: pack.second_years_to_end(p["cyclesPerYear"], r.id) for r in s.rests}
        rows.append(p)
    payload = {
        "headsets": [h.model_dump(by_alias=True) for h in pack.plan_headsets()],
        "assumptions": {
            "cycleFadePerCycle": pack.CYCLE_FADE_PER_CYCLE,
            "calendarFadePerYear": pack.CALENDAR_FADE_PER_YEAR,
            "weeksPerYear": pack.WEEKS_PER_YEAR,
            "endOfLife": pack.END_OF_LIFE,
            "warrantyYears": pack.WARRANTY_YEARS,
        },
        "second": s.model_dump(by_alias=True),
        "rows": rows,
    }
    text = json.dumps(payload, indent=1) + "\n"
    if os.environ.get("PACK_WRITE_FIXTURE"):
        FIXTURE.write_text(text)
    assert FIXTURE.read_text() == text
