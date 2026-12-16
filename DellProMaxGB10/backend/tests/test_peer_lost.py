"""The ``peer-lost`` scenario (TI-012): two boxes are one failure domain."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants
from twinkit.viz import assert_viz

from app.anatomy import ANATOMY
from app.engine import (
    BIG_FIRST_GB,
    BIG_GB,
    PAIR_TPS,
    SINGLE_TPS,
    SMALL_GB,
    fits,
    recovery_seconds,
    simulate,
    simulate_peer_lost,
)
from app.leveling import LEVELS, registry
from app.main import app as api

TRACE = simulate_peer_lost()
BY_PHASE = {s.phase: s for s in TRACE}
PROFILE = TraceProfile(
    phases=["steady", "peerlost", "failed", "rejoin", "retrain", "reload",
            "recovered", "fallback"],
    anatomy=ANATOMY,
)
client = TestClient(api)


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_peer_lost)


def test_while_the_link_is_down_the_split_model_produces_nothing_from_128_gb():
    down = [s for s in TRACE if not s.link_up and s.requested_model_gb == BIG_GB]
    assert [s.phase for s in down] == ["peerlost", "failed", "rejoin"]
    for s in down:
        assert s.tokens_per_second == 0, s.phase
        assert s.memory_pool_gb == 128, s.phase
        assert s.partial_model_gb == BIG_FIRST_GB, s.phase
        assert s.units_able_to_serve == 0, s.phase


def test_no_step_serves_the_big_model_with_one_unit():
    for s in TRACE:
        if s.requested_model_gb == BIG_GB and s.tokens_per_second > 0:
            assert s.units_powered == 2 and s.link_up, s.phase
            assert s.units_able_to_serve == 2, s.phase
    assert not fits(BIG_GB, 1)


def test_the_fallback_fits_one_box_and_uses_the_computed_single_box_rate():
    s = BY_PHASE["fallback"]
    assert fits(s.requested_model_gb, 1) and s.requested_model_gb == SMALL_GB
    assert s.units_powered == 1 and s.units_able_to_serve == 1
    assert s.tokens_per_second == SINGLE_TPS == simulate()[4].tokens_per_second
    assert not s.load_refused


def test_tokens_lost_is_outage_seconds_at_the_healthy_rate():
    for s in TRACE:
        assert abs(s.tokens_lost - s.outage_seconds * PAIR_TPS) <= 0.5, s.phase
    lost = [s.tokens_lost for s in TRACE]
    assert lost == sorted(lost) and lost[0] == 0


def test_the_outage_is_the_pairing_traces_own_durations():
    boot, train, load = recovery_seconds()
    assert (boot, train, load) == (38, 10, 47)
    assert BY_PHASE["reload"].outage_seconds == boot + train + load
    start = BY_PHASE["peerlost"].elapsed_seconds
    for phase, after in [("rejoin", boot), ("retrain", boot + train),
                         ("reload", boot + train + load)]:
        assert BY_PHASE[phase].elapsed_seconds - start == after
        assert BY_PHASE[phase].outage_seconds == after


def test_no_switch_and_no_second_path():
    assert all(s.switches_between_units == 0 for s in TRACE)


def test_the_first_step_is_the_pairing_traces_steady_state():
    last = simulate()[-1].model_dump()
    first = TRACE[0].model_dump()
    for key, value in last.items():
        if key not in {"step", "label", "description", "cycle_cost"}:
            assert first[key] == value, key


def test_the_default_answer_has_none_of_the_scenario_fields():
    body = client.get("/api/pair").json()
    assert set(body) == {"trace", "viz", "introTitle", "intro", "tokenSegments"}
    for step in body["trace"]:
        assert not {"tokensLost", "outageSeconds", "unitsAbleToServe", "partialModelGb"} & set(step)


def test_scenario_routes():
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["peer-lost"]
    assert client.get("/api/pair?scenario=nope").status_code == 404
    for level in LEVELS:
        body = client.get(f"/api/pair?scenario=peer-lost&level={level}").json()
        assert body["scenario"] == "peer-lost" and len(body["trace"]) == len(TRACE)
        assert body["trace"][-1]["tokensLost"] == TRACE[-1].tokens_lost
        assert body["assumptions"] and body["intro"]
    assert_viz(client.get("/api/pair?scenario=peer-lost").json())


def test_every_step_is_authored_at_all_five_levels():
    reg = registry()
    for s in TRACE:
        assert set(reg[s.description]) == set(LEVELS), s.phase


def test_the_switch_point_is_said_once():
    text = " ".join(s.description for s in TRACE)
    assert text.count("A switch between the two") == 1
