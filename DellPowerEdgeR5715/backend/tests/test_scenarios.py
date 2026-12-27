"""The scenario routes: the story is the default, every listed id serves its
own trace, an unknown id is a 404, and each record says what is an estimate."""

from __future__ import annotations

import json
import pathlib

from fastapi.testclient import TestClient

from app.clocks import clock
from app.engine import AS_TESTED_ID, BIG_CPU_ID, BUILDS, DEFAULT_READER_ID, STORY_ID, TEN_GBE_ID, WIDE_STRIP_ID, simulate
from app.main import app as api
from app.scenarios import CONTRAST, SCENARIOS

REPO = pathlib.Path(__file__).resolve().parents[3]
client = TestClient(api)


def test_scenarios_route_lists_the_six_in_order():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == [s.id for s in SCENARIOS] == list(BUILDS)
    assert ids[0] == STORY_ID


def test_the_default_trace_is_the_story():
    assert client.get("/api/backup").json() == client.get(f"/api/backup?scenario={STORY_ID}").json()


def test_each_scenario_serves_its_own_trace_build_and_clock():
    for s in SCENARIOS:
        body = client.get(f"/api/backup?scenario={s.id}").json()
        assert body["scenario"]["id"] == s.id
        assert body["trace"] == [x.model_dump(by_alias=True, mode="json") for x in simulate(s.id)]
        assert body["build"] == BUILDS[s.id].model_dump(by_alias=True)
        assert body["clock"] == clock(BUILDS[s.id]).model_dump(by_alias=True, mode="json")
        assert len(body["trace"]) == 10 and len(body["processors"]) == 4 and len(body["measured"]) == 4


def test_unknown_scenario_is_a_404():
    r = client.get("/api/backup?scenario=no-such")
    assert r.status_code == 404 and "/api/scenarios" in r.json()["detail"]


def test_every_scenario_says_its_times_are_estimates_and_names_its_sources():
    for s in SCENARIOS:
        assert "Every time on this page is an estimate" in s.basis, s.id
        assert s.sources and all(x.url.startswith("https://") for x in s.sources)
        assert s.hero_metric == "stages the processor limits"


def test_the_scenarios_carry_the_engines_numbers():
    by = {s.id: s for s in SCENARIOS}
    assert "12.1 min / 1.63 h per TB / 6.87 d" in by[STORY_ID].summary
    assert "212.8 min / 2.36 h per TB / 6.87 d" in by[AS_TESTED_ID].summary
    assert "1GbE connection" in by[AS_TESTED_ID].basis
    assert "21.3 min" in by[TEN_GBE_ID].summary
    assert "13.33 d" in client.get(f"/api/scenarios?level=5").json()[3]["summary"]
    assert "0.96 h per TB / 2.99 d" in by[WIDE_STRIP_ID].summary and "403" in by[WIDE_STRIP_ID].basis
    assert "$3,393.59" in by[BIG_CPU_ID].summary and "85 W" in by[BIG_CPU_ID].summary


def test_the_response_lists_what_is_estimated():
    body = client.get("/api/backup").json()
    text = " ".join(body["estimates"])
    for word in ("7,200 rpm", "twinkit.hdd", "70%", "64 KiB", "94%", "Ryzen 7 2700X", "RAID 6"):
        assert word in text, word


def test_contrast_links_the_sibling_twins_on_their_registered_ports():
    ports = json.loads((REPO / "ports.json").read_text())
    registry = ports.get("components") or ports.get("twins") or ports
    assert [c.twin for c in CONTRAST] == ["DellPowerEdgeR7725xd", "PhysicsME5", "DellPowerEdgeR7715"]
    for c in CONTRAST:
        assert registry[c.twin]["frontend"] == c.frontend_port, c.twin
    assert client.get("/api/backup").json()["contrast"][0]["twin"] == "DellPowerEdgeR7725xd"


def test_the_readme_tables_are_the_engine():
    readme = (REPO / "DellPowerEdgeR5715" / "README.md").read_text()
    for s in simulate():
        assert f"| {s.step} | `{s.phase}` | {s.label} |" in readme, s.step
    for sid, b in BUILDS.items():
        c = clock(b)
        assert f"| `{sid}` | {c.ingest_minutes:g} | {c.restore_hours_per_tb:g} | {c.verify_days:g} |" in readme, sid
