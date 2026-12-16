"""A fault after the consolidation (app/scenarios.py): the ledger, the two
limits, and the routes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.scenarios as sc
from app.anatomy import ANATOMY
from app.engine import NEW_CORES, simulate
from app.leveling import LEVELS, leveled
from app.main import app as api
from app.viz import FAULT_VIZ
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

PROFILE = TraceProfile(
    phases=["running", "fault", "restart", "degraded", "repaired"], anatomy=ANATOMY
)
CASES = {
    "lone": sc.simulate_lone,
    "pair-256": lambda: sc.simulate_pair(256),
    "pair-128": lambda: sc.simulate_pair(128),
}


def test_the_module_is_pure():
    assert_engine_is_pure(sc)


@pytest.mark.parametrize("name", CASES)
def test_invariants_and_ledger(name):
    trace = CASES[name]()
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(CASES[name])
    for s in trace:
        assert s.workloads_on_old + s.workloads_on_new + s.workloads_stranded == 104
        assert s.workloads_down == s.workloads_stranded
        assert sum(s.server_workloads) == s.workloads_on_new
        for running, up in zip(s.server_workloads, s.server_up):
            assert up or running == 0
            assert running * 4 <= NEW_CORES
            assert running * 48 <= 32 * (s.memory_on_survivor_gb // 32 or 256)


def test_a_lone_server_takes_all_104_down_until_repair():
    trace = sc.simulate_lone()
    assert [s.workloads_down for s in trace] == [0, 104, 104, 104, 0]
    assert [s.unplanned_restarts for s in trace] == [0, 0, 0, 0, 104]
    assert [s.limited_by for s in trace[1:4]] == ["no server"] * 3


def test_with_256_gb_dimms_the_survivor_takes_the_other_52():
    trace = sc.simulate_pair(256)
    assert [s.workloads_down for s in trace] == [0, 52, 0, 0, 0]
    assert trace[2].server_workloads == [104, 0]
    assert trace[2].cores_committed_new == 416 <= trace[2].cores_online_new == 512
    assert trace[2].memory_needed_gb == 4992 <= trace[2].memory_on_survivor_gb == 8192
    assert trace[-1].unplanned_restarts == 52


def test_with_128_gb_dimms_19_stay_down_with_cores_free():
    trace = sc.simulate_pair(128)
    assert [s.workloads_down for s in trace] == [0, 52, 19, 19, 0]
    s = trace[3]
    assert s.server_workloads[0] == 85 == 4096 // 48
    assert s.limited_by == "memory"
    assert s.cores_online_new - s.cores_committed_new == 172
    assert s.memory_on_survivor_gb - s.memory_used_on_survivor_gb < 48
    assert [x.unplanned_restarts for x in trace] == [0, 0, 33, 33, 52]


def test_the_routes():
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["consolidation", "lone-server-fails", "one-of-two-fails"]
    plain = client.get("/api/consolidate").json()
    assert client.get("/api/consolidate?scenario=consolidation").json() == plain
    assert client.get("/api/consolidate?dimm=128").json() == plain
    assert "workloadsDown" not in plain["trace"][0]
    assert len(plain["trace"]) == len(simulate())
    for query, down in (("256", 0), ("128", 19)):
        body = client.get(f"/api/consolidate?scenario=one-of-two-fails&dimm={query}").json()
        assert body["trace"][3]["workloadsDown"] == down
        assert_viz(body, tolerance=0)
        assert body["viz"] == FAULT_VIZ.model_dump(by_alias=True)
    lone = client.get("/api/consolidate?scenario=lone-server-fails&dimm=128").json()
    assert lone["dimmGb"] == 256
    assert_viz(lone, tolerance=0)
    assert client.get("/api/consolidate?scenario=nope").status_code == 404
    assert client.get("/api/consolidate?scenario=one-of-two-fails&dimm=64").status_code == 422


@pytest.mark.parametrize("name", CASES)
def test_every_step_reads_differently_at_adjacent_levels(name):
    for state in CASES[name]():
        texts = [leveled(state, level).description for level in LEVELS]
        assert all(texts)
        assert all(a != b for a, b in zip(texts, texts[1:]))
        assert len(texts[0]) > len(texts[-1])


def test_the_map_fixture_is_the_engines_own_trace():
    """frontend/test/nodeGlyphs.test.ts reads this saved 128 GB trace."""
    keys = {
        "workloadsOnNew", "workloadsDown", "oldPerServer", "oldPoweredPerServer",
        "coresOnlineNew", "coresCommittedNew", "serverUp", "serverWorkloads",
    }
    path = Path(__file__).resolve().parents[2] / "frontend/test/fixtures/fault.json"
    assert json.loads(path.read_text()) == [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k in keys}
        for s in sc.simulate_pair(128)
    ]
