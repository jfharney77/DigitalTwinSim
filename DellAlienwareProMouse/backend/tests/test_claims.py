"""The figures page and the HTTP surface: Dell's sentences beside what
follows from them, the scenarios, and the acceptance criteria of DCI-347 as
served."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import mouse
from app.claims import CLAIMS
from app.engine import SCENARIO_RATES
from app.leveling import LEVELS
from app.main import app as api

client = TestClient(api)


def test_every_dell_fact_is_served_in_dells_words():
    served = {f["id"]: f["text"] for f in client.get("/api/claims").json()["facts"]}
    assert served == {f.id: f.text for f in mouse.DELL}


def test_the_rate_table_marks_dells_two_run_times_and_estimates_the_rest():
    rows = {r["rateHz"]: r for r in client.get("/api/claims").json()["rates"]}
    assert rows[1000]["runtimeH"] == 120.0 and rows[1000]["runtimeSource"] == "dell"
    assert rows[4000]["runtimeH"] == 32.0 and rows[4000]["runtimeSource"] == "dell"
    for rate in (125, 500, 2000, 8000):
        assert rows[rate]["runtimeSource"] == "estimate"
    assert not rows[8000]["wirelessOffered"] and rows[8000]["link"] == "wired"
    assert [r for r in rows if not rows[r]["onDellsPage"]] == [125, 500, 2000]


def test_the_capacity_rows_are_a_bound_and_an_estimate_and_neither_is_dells():
    upper, likely = CLAIMS.capacity
    assert (upper.id, upper.eta, upper.estimated) == ("upper", 1.0, False)
    assert upper.capacity_wh == 2.5 and round(upper.capacity_mah) == 676
    assert (likely.id, likely.eta, likely.estimated) == ("likely", 0.85, True)
    assert likely.capacity_wh == 2.125
    for level in LEVELS:
        note = client.get(f"/api/claims?level={level}").json()["capacityNote"]
        assert "Dell" in note
        assert "upper bound" in note or "at most" in note or "cannot be bigger" in note, level
    assert "Battery capacity, in mAh or Wh" in CLAIMS.not_stated


def test_the_wired_only_reason_is_an_inference_at_every_level():
    for level in LEVELS:
        note = client.get(f"/api/claims?level={level}").json()["wiredNote"].lower()
        assert "inference" in note or "guess" in note, level
        assert "reason" in note or "why" in note, level


def test_the_line_is_called_the_twins_and_its_limit_is_stated():
    for level in (1, 3):
        note = client.get(f"/api/claims?level={level}").json()["lineNote"]
        assert "91.7%" in note and "3.75" in note
        assert "straight line" in note or "line" in note
    assert "Linearity assumed" in client.get("/api/claims?level=5").json()["lineNote"]


def test_the_test_conditions_are_listed_as_not_stated():
    assert any("conditions" in s for s in CLAIMS.not_stated)
    assert any("8 kHz" in s for s in CLAIMS.not_stated)


def test_constants_say_whose_they_are():
    by_id = {c.id: c for c in CLAIMS.constants}
    assert len(by_id) == len(CLAIMS.constants)
    for cid in ("runtime-1khz", "runtime-4khz", "fast-charge", "charge-w", "dpi", "speed"):
        assert by_id[cid].origin == "dell" and not by_id[cid].estimated
    for cid in ("line", "extra-rates", "report-bits", "charge-eta", "cell-v"):
        assert by_id[cid].origin == "estimate" and by_id[cid].estimated
    assert by_id["mean-wait"].origin == "definition"
    assert by_id["reflex"].origin == "twin" and "16.5" in by_id["reflex"].value


def test_the_reflex_share_is_served():
    body = client.get("/api/claims").json()
    assert body["reflexShare"] == pytest.approx(0.375 / 16.5, abs=1e-6)
    assert "2.3%" in body["reflexNote"]


def test_the_source_is_the_page_in_sources_json():
    import pathlib

    path = pathlib.Path(__file__).resolve().parents[2] / "sources.json"
    entry = {e["url"]: e for e in json.loads(path.read_text())}[CLAIMS.source_url]
    assert entry["dateAccessed"] == CLAIMS.read_on == mouse.READ_ON
    assert entry["howRead"] == "opened"


# --- the click endpoint and its scenarios -----------------------------------------


def test_the_default_click_is_4khz_wireless():
    body = client.get("/api/click").json()
    assert body["scenario"] is None
    assert [s["phase"] for s in body["trace"]] == [
        "idle", "press", "switch", "sample", "report", "dongle", "host"]
    assert {s["rateHz"] for s in body["trace"]} == {4000}
    step = body["trace"][4]
    assert (step["waitMs"], step["worstWaitMs"], step["dellResponseMs"]) == (0.125, 0.25, 0.25)
    for key in ("rateHz", "waitMs", "drainRelative", "runtimeH", "countsPerReport",
                "msBoughtPerHourOfBattery"):
        assert all(key in s for s in body["trace"]), key
    assert len(body["rates"]) == 6 and len(body["motion"]) == 16


def test_scenarios_list_the_other_five_rates():
    infos = client.get("/api/scenarios").json()
    assert [i["id"] for i in infos] == list(SCENARIO_RATES)
    assert {i["rateHz"] for i in infos} == {125, 500, 1000, 2000, 8000}
    by_id = {i["id"]: i for i in infos}
    assert by_id["wired-8khz"]["link"] == "wired"
    assert [i["id"] for i in infos if not i["onDellsPage"]] == ["rate-125hz", "rate-500hz", "rate-2khz"]


@pytest.mark.parametrize("scenario", sorted(SCENARIO_RATES))
def test_each_scenario_plays_its_rate(scenario):
    body = client.get(f"/api/click?scenario={scenario}").json()
    assert body["scenario"] == scenario
    assert {s["rateHz"] for s in body["trace"]} == {SCENARIO_RATES[scenario]}
    assert body["introTitle"] and body["intro"]


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/click?scenario=rate-3khz")
    assert r.status_code == 404 and "see /api/scenarios" in r.json()["detail"]


def test_a_scenario_never_changes_the_default():
    before = client.get("/api/click").json()
    for scenario in SCENARIO_RATES:
        client.get(f"/api/click?scenario={scenario}")
    assert client.get("/api/click").json() == before


def test_8khz_is_served_as_not_offered_wireless_with_no_reason_of_ours():
    body = client.get("/api/click?scenario=wired-8khz").json()
    assert all(not s["wirelessOffered"] for s in body["trace"])
    hop = body["trace"][5]
    assert hop["phase"] == "cable" and "gives no reason" in hop["description"]
    for level in LEVELS:
        text = client.get(f"/api/click?scenario=wired-8khz&level={level}").json()["trace"][5]["description"].lower()
        assert "inference" in text or "guess" in text, level


def test_numbers_do_not_change_with_the_reading_level():
    for query in ("", "&scenario=rate-500hz", "&scenario=wired-8khz"):
        numeric = []
        for level in (1, 5):
            body = client.get(f"/api/click?level={level}{query}").json()
            numeric.append([
                {k: v for k, v in s.items() if isinstance(v, (int, float, bool))}
                for s in body["trace"]
            ])
        assert numeric[0] == numeric[1]
