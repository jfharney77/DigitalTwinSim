"""The three scenarios: listed, served, 404 for an unknown id, and the story left alone."""

from __future__ import annotations

import json
import pathlib

from fastapi.testclient import TestClient

from app import scenarios
from app.engine import ESTIMATE_ID, LIQUID_ID, STORY_ID, TRACES, simulate
from app.main import app as api
from app.scenarios import CONTRAST, SCENARIOS
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)
REPO = pathlib.Path(__file__).resolve().parents[3]


def test_scenarios_module_is_pure():
    assert_engine_is_pure(scenarios)


def test_scenarios_are_listed_story_first():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == [STORY_ID, LIQUID_ID, ESTIMATE_ID] == [s.id for s in SCENARIOS] == list(TRACES)


def test_the_default_is_the_story_and_naming_it_changes_nothing():
    assert client.get("/api/licence").json() == client.get(f"/api/licence?scenario={STORY_ID}").json()


def test_each_scenario_serves_its_own_trace():
    for s in SCENARIOS:
        body = client.get(f"/api/licence?scenario={s.id}").json()
        assert body["scenario"]["id"] == s.id
        assert body["trace"] == [x.model_dump(by_alias=True, mode="json") for x in simulate(s.id)]
        assert len(body["trace"]) == 9 and len(body["menu"]) == 18 and len(body["lines"]) == 18


def test_unknown_scenario_is_a_404():
    r = client.get("/api/licence?scenario=no-such")
    assert r.status_code == 404 and "/api/scenarios" in r.json()["detail"]


def test_the_estimate_is_marked_in_the_response_and_the_sourced_story_is_not():
    est = client.get(f"/api/licence?scenario={ESTIMATE_ID}").json()
    assert est["basis"]["estimate"] is True and est["assumptions"]["model"] == "cube-root"
    assert est["assumptions"]["flatHardwareUsd"] == 20000 and est["assumptions"]["uncoreW"] == 60
    assert all(s["estimate"] for s in est["trace"])
    assert all("(estimate)" in s["label"] for s in est["trace"])
    assert "estimate" in est["scenario"]["basis"].lower()
    story = client.get("/api/licence").json()
    assert story["basis"]["estimate"] is False and story["assumptions"]["model"] == "amd-clocks"
    assert story["basis"]["workUnit"] == "core-GHz"
    assert "twin's model" in story["scenario"]["basis"]


def test_with_liquid_says_what_it_assumes():
    body = client.get(f"/api/licence?scenario={LIQUID_ID}").json()
    assert body["assumptions"]["liquidOverLimit"] is True
    assert any("liquid" in e for e in body["basis"]["estimates"])
    assert "assumption" in body["scenario"]["basis"]


def test_contrast_links_the_two_sibling_twins_on_their_registered_ports():
    ports = json.loads((REPO / "ports.json").read_text())
    registry = ports.get("components") or ports.get("twins") or ports
    assert [c.twin for c in CONTRAST] == ["DellPowerEdgeR6715", "DellPowerEdgeR7725"]
    for c in CONTRAST:
        assert registry[c.twin]["frontend"] == c.frontend_port, c.twin
    assert client.get("/api/licence").json()["contrast"][0]["twin"] == "DellPowerEdgeR6715"


def test_the_readme_table_is_the_trace():
    readme = (REPO / "DellPowerEdgeR7715" / "README.md").read_text()
    for s in simulate():
        assert f"| `{s.phase}` |" in readme, s.phase
        assert f"${s.best_cost_per_work:,.2f}" in readme, s.phase
        assert f"{s.licence_share_pct:g}%" in readme, s.phase
    for scenario in TRACES:
        for c in client.get(f"/api/licence?scenario={scenario}").json()["crossovers"]:
            assert f"{c['licencePerCoreYear']:,.2f}" in readme, (scenario, c)
