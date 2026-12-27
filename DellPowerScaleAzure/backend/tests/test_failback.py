"""Failover and failback (TI-135): the way out moves nothing, the way home
moves whatever the failure destroyed."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import failback
from app.anatomy import ANATOMY
from app.engine import (
    DAILY_CHANGE_TB,
    DATASET_TB,
    EFFECTIVE_GBPS,
    simulate,
    tb_per_minute,
    transfer_minutes,
)
from app.failback import SCENARIO_IDS, failback_rows, returned_tb, simulate_failover
from app.leveling import leveled_all
from app.main import app
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["fail", "allow_writes", "azure_work", "return", "reverse_sync", "quiesce", "home"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY, strict_clock=False)
client = TestClient(app)


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_trace_invariants(scenario):
    assert_trace_invariants(simulate_failover(scenario), PROFILE)
    assert_deterministic(lambda: simulate_failover(scenario))


def test_the_module_is_pure():
    assert_engine_is_pure(failback)


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_never_two_writable_sides(scenario):
    trace = simulate_failover(scenario)
    sides = [s.writable_sides for s in trace]
    assert sides == [0, 1, 1, 1, 1, 0, 1]
    for s in trace:
        assert s.writable_sides == int(s.source_writable) + int(s.target_writable)
    assert trace[-1].source_writable and not trace[-1].target_writable


@pytest.mark.parametrize("days", [1, 3, 7, 30])
def test_what_returns_and_how_long_it_takes(days):
    assert returned_tb("outage", days) == pytest.approx(days * DAILY_CHANGE_TB)
    assert returned_tb("cluster-lost", days) >= DATASET_TB
    for scenario in SCENARIO_IDS:
        trace = simulate_failover(scenario, days)
        step = next(s for s in trace if s.phase == "reverse_sync")
        assert step.returned_tb == returned_tb(scenario, days)
        assert step.transfer_minutes == transfer_minutes(step.returned_tb, EFFECTIVE_GBPS)
        assert step.transferred_tb - trace[0].transferred_tb == pytest.approx(
            tb_per_minute(step.link_gbps) * step.transfer_minutes, abs=0.05
        )


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_failover_itself_moves_no_bytes(scenario):
    before, allow = simulate_failover(scenario)[:2]
    assert allow.phase == "allow_writes" and allow.target_writable
    assert (allow.link_gbps, allow.transfer_minutes, allow.returned_tb) == (0.0, 0, 0.0)
    assert allow.transferred_tb == before.transferred_tb == simulate()[-1].transferred_tb


def test_the_three_day_figures():
    outage, lost = failback_rows(3)
    assert (outage.returned_tb, outage.return_minutes, outage.egress_usd) == (6.48, 108, 162.0)
    assert (lost.returned_tb, lost.return_minutes, lost.egress_usd) == (114.48, 1908, 2862.0)
    assert lost.return_minutes / 60 >= 30


def test_scenarios_route_and_404():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == list(SCENARIO_IDS)
    for sid in ids:
        body = client.get("/api/extend", params={"scenario": sid, "days": 5}).json()
        assert body["scenario"] == sid and body["days"] == 5
        assert body["trace"][-1]["writableSides"] == 1
    assert client.get("/api/extend?scenario=meteor").status_code == 404
    assert client.get("/api/extend?scenario=outage&days=0").status_code == 422


def test_the_default_answer_carries_no_failover_fields():
    body = client.get("/api/extend").json()
    assert "scenario" not in body
    assert not {"writableSides", "returnedTb", "egressUsd", "sourceWritable"} & set(body["trace"][0])
    assert client.get("/api/extend?days=7").json() == body


def test_prose_is_leveled_and_registers_without_conflict():
    for days in (1, 3, 7):
        for scenario in SCENARIO_IDS:
            trace = simulate_failover(scenario, days)
            one, five = leveled_all(trace, 1), leveled_all(trace, 5)
            assert all(a.description != b.description for a, b in zip(one, five))
