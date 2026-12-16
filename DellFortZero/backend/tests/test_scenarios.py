"""The engine-down scenario (app/scenarios.py, TI-085)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import scenarios
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app
from app.scenarios import (
    COHORT,
    ENGINE_AVAILABILITY,
    LIFETIME_S,
    replica_availability,
    seconds_left,
    sessions_live,
    simulate_engine_down,
)
from app.viz import OUTAGE_VIZ
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

SHARED = ["grant", "outage", "expiring", "lockedout"]
ENDINGS = {False: ["recovery"], True: ["bypass", "inherited", "recovery"]}


@pytest.mark.parametrize("bypass", [False, True])
def test_trace_invariants(bypass):
    profile = TraceProfile(phases=SHARED + ENDINGS[bypass], anatomy=ANATOMY)
    assert_trace_invariants(simulate_engine_down(bypass), profile)
    assert_deterministic(lambda: simulate_engine_down(bypass))


def test_the_module_is_pure():
    assert_engine_is_pure(scenarios)


def test_the_lifetime_is_the_traces_own():
    grant = next(s for s in simulate() if s.phase == "grant")
    assert LIFETIME_S == grant.trust_ttl_seconds


@pytest.mark.parametrize("bypass", [False, True])
def test_no_grant_is_issued_between_outage_and_recovery(bypass):
    trace = simulate_engine_down(bypass)
    start = next(i for i, s in enumerate(trace) if s.phase == "outage")
    down = [s for s in trace[start:] if s.phase != "recovery"]
    assert len({s.engine_grants_issued for s in down}) == 1
    assert not any(s.engine_up for s in down)
    # Nor does any one session's lease ever get longer while it is down.
    for a, b in zip(down, down[1:]):
        for x, y in zip(a.edges, b.edges):
            assert y.seconds_left <= x.seconds_left


def test_live_sessions_fall_linearly_and_reach_zero_at_one_lifetime():
    spacing = LIFETIME_S // COHORT
    assert [sessions_live(k * spacing) for k in range(COHORT + 1)] == list(
        range(COHORT, -1, -1)
    )
    assert sessions_live(LIFETIME_S - 1) == 1
    assert sessions_live(LIFETIME_S) == 0
    assert sessions_live(150) == COHORT // 2
    assert max(seconds_left(0)) == LIFETIME_S
    trace = simulate_engine_down()
    locked = next(s for s in trace if s.phase == "lockedout")
    assert (locked.elapsed_seconds, locked.sessions_live) == (LIFETIME_S, 0)
    for s in trace:
        if s.phase in ("outage", "expiring", "lockedout"):
            assert s.sessions_live == sessions_live(s.elapsed_seconds)


def test_edges_close_one_at_a_time():
    live = [
        s.sessions_live
        for s in simulate_engine_down()
        if s.phase in ("outage", "expiring", "lockedout")
    ]
    assert [a - b for a, b in zip(live, live[1:])] == [1] * COHORT


def test_failing_closed_grants_nothing_implicitly():
    assert all(s.implicit_trust_grants == 0 for s in simulate_engine_down(False))
    last = simulate_engine_down(False)[-1]
    assert (last.sessions_live, last.engine_grants_issued) == (COHORT, 2 * COHORT)


def test_only_the_bypass_takes_implicit_trust_above_zero():
    trace = simulate_engine_down(True)
    for s in trace:
        rule = s.phase in ENDINGS[True]
        assert (s.implicit_trust_grants > 0) == rule, s.phase
    # The intruder is one of them, and the engine returning changes nothing.
    assert [s.implicit_trust_grants for s in trace[-3:]] == [
        COHORT,
        COHORT + 1,
        COHORT + 1,
    ]
    assert trace[-1].engine_up and trace[-1].sessions_on_rule == COHORT + 1


def test_the_two_endings_share_the_outage():
    a, b = simulate_engine_down(False), simulate_engine_down(True)
    n = next(i for i, s in enumerate(a) if s.phase == "lockedout") + 1
    assert a[:n] == b[:n]


def test_replica_availability_is_computed():
    a = ENGINE_AVAILABILITY
    assert replica_availability(a, 1) == pytest.approx(a)
    assert replica_availability(a, 2) == pytest.approx(1 - (1 - a) ** 2)
    assert replica_availability(0.9, 2) == pytest.approx(0.99)
    served = TestClient(app).get("/api/access?scenario=engine-down").json()["replicas"]
    assert served["combined"] == replica_availability(served["single"], 2)


def test_the_lifetime_sentence_matches_the_functions():
    note = scenarios.lifetime_note()
    for words in ("3 of 6", "1.5 of 6", "from 150 s to 300 s"):
        assert words in note


@pytest.mark.parametrize("query", ["", "&bypass=true"])
def test_served_scenario_and_its_charts(query):
    body = TestClient(app).get("/api/access?scenario=engine-down" + query).json()
    assert body["scenario"] == "engine-down"
    assert body["bypass"] is bool(query)
    assert "sessionsLive" in body["trace"][0]
    assert body["viz"] == OUTAGE_VIZ.model_dump(mode="json", by_alias=True)
    assert_viz(body)


def test_routes_refuse_what_they_do_not_serve():
    client = TestClient(app)
    assert client.get("/api/access?scenario=nope").status_code == 404
    assert client.get("/api/access?bypass=true").status_code == 422
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["engine-down"]


def test_the_default_answer_carries_no_scenario_fields():
    body = TestClient(app).get("/api/access").json()
    assert set(body) == {"trace", "viz"}
    assert "sessionsLive" not in body["trace"][0]
