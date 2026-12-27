"""The HTTP surface: the trace endpoint, its scenarios, and the 404."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.engine import simulate, simulate_single_node
from app.leveling import LEVELS
from app.main import app as api
from app.scenarios import DEFAULT_ID, SCENARIOS, SINGLE_NODE_ID

client = TestClient(api)


def test_the_default_trace_is_the_three_node_expansion():
    bare = client.get("/api/expand").json()
    named = client.get(f"/api/expand?scenario={DEFAULT_ID}").json()
    assert bare == named
    assert bare["scenario"]["id"] == DEFAULT_ID and bare["scenario"]["isDefault"]
    assert [s["phase"] for s in bare["trace"]] == [s.phase for s in simulate()]


def test_the_counterfactual_is_served_and_leaves_the_default_alone():
    before = client.get("/api/expand").json()
    other = client.get(f"/api/expand?scenario={SINGLE_NODE_ID}").json()
    assert other["scenario"]["id"] == SINGLE_NODE_ID
    assert [s["phase"] for s in other["trace"]] == [s.phase for s in simulate_single_node()]
    assert other["trace"][-1]["unprovisionedNodes"] == 1
    assert client.get("/api/expand").json() == before


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/expand?scenario=two-nodes")
    assert r.status_code == 404 and "/api/scenarios" in r.json()["detail"]


def test_scenarios_are_listed_with_exactly_one_default():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [s.id for s in SCENARIOS]
    assert [s["id"] for s in listed if s["isDefault"]] == [DEFAULT_ID]


def test_the_wire_names_the_frontend_reads():
    step = client.get("/api/expand").json()["trace"][-1]
    for key in ("usedF600Tb", "usedF910Tb", "usableTb", "unprovisionedNodes",
                "pathsChanged", "nodePools", "placements", "moves", "clusterNodes"):
        assert key in step, key
    pool = step["nodePools"][0]
    for key in ("nodeIds", "compatibilityClass", "drivesPerNode", "driveTb", "usedPercent"):
        assert key in pool, key


def test_every_level_serves_every_scenario():
    for scenario in (DEFAULT_ID, SINGLE_NODE_ID):
        texts = {}
        for level in LEVELS:
            body = client.get(f"/api/expand?scenario={scenario}&level={level}").json()
            assert all(s["description"].strip() for s in body["trace"])
            texts[level] = [s["description"] for s in body["trace"]]
        assert texts[1] != texts[3] != texts[5]
