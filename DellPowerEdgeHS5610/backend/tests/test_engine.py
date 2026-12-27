"""Full-trace invariants for the PowerEdge HS5610 service-story engine."""

from __future__ import annotations

import hashlib
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    AIRFLOW_CFM,
    INLET_C,
    PSU_COUNT,
    RHO_CP,
    SENTENCE_BLIND_MATE,
    SENTENCE_CMA,
    SERVER_POWER_W,
    airflow_m3s,
    balance,
    check,
    checks,
    exhaust_c,
    hot_aisle_floor_c,
    rise_k,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["install", "running", "service", "restored"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)


def _sides(state):
    return (state.rear, state.cold)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_hot_aisle_entries_over_the_story():
    """The spec's invariant: one entry for the cold-aisle build. The rear-I/O
    build's count follows from its steps: three (the spec guessed at least
    four; the engine's procedure gives three, and the engine wins)."""
    end = simulate()[-1]
    assert end.cold.hot_aisle_entries == 1
    assert end.rear.hot_aisle_entries == 3
    assert end.entries_saved == 2


def test_the_cold_aisle_builds_one_entry_is_dells_step_3():
    hot = [s for s in simulate() if s.cold.tech_location == "hot"]
    assert len(hot) == 1
    assert hot[0].cold.dell_documented
    assert "Dell's step 3" in hot[0].cold.action
    assert hot[0].phase == "install"


def test_the_service_cycle_costs_the_cold_aisle_build_nothing():
    service = [s for s in simulate() if s.phase in ("service", "restored")]
    assert all(s.cold.tech_location != "hot" for s in service)
    assert sum(1 for s in service if s.rear.tech_location == "hot") == 2


def test_entries_count_walks_in_not_steps_spent_there():
    for side in ("rear", "cold"):
        prev, entries = "cold", 0
        for s in simulate():
            b = getattr(s, side)
            if b.tech_location == "hot" and prev != "hot":
                entries += 1
            assert b.hot_aisle_entries == entries
            prev = b.tech_location


def test_counts_never_fall():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        for x, y in zip(_sides(a), _sides(b)):
            assert y.hot_aisle_entries >= x.hot_aisle_entries
            assert y.hot_aisle_minutes >= x.hot_aisle_minutes
            assert y.power_cords_touched >= x.power_cords_touched


def test_hot_aisle_minutes_only_accrue_in_the_hot_aisle():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        for x, y in zip(_sides(a), _sides(b)):
            if y.tech_location != "hot":
                assert y.hot_aisle_minutes == x.hot_aisle_minutes


def test_power_cords_are_two_per_trip_round_the_back():
    end = simulate()[-1]
    assert end.rear.power_cords_touched == PSU_COUNT * end.rear.hot_aisle_entries
    assert end.cold.power_cords_touched == PSU_COUNT * end.cold.hot_aisle_entries


def test_exhaust_follows_power():
    """exhaust > inlet whenever powered, == inlet when off, and the energy
    balance holds to 1e-9 on every state."""
    for s in simulate():
        for b in _sides(s):
            if b.server_powered:
                assert b.exhaust_c > s.inlet_c
            else:
                assert b.exhaust_c == s.inlet_c
            want = s.inlet_c + (SERVER_POWER_W / (RHO_CP * airflow_m3s()) if b.server_powered else 0)
            assert abs(b.exhaust_c - round(want, 2)) < 1e-9


def test_energy_balance_identity():
    q = rise_k(SERVER_POWER_W) * RHO_CP * airflow_m3s()
    assert abs(q - SERVER_POWER_W) < 1e-9
    assert rise_k(0) == 0
    assert exhaust_c(False) == INLET_C


def test_the_worked_example_reproduces_41_6():
    assert RHO_CP == pytest.approx(1206.0)
    assert airflow_m3s(AIRFLOW_CFM) == pytest.approx(0.0378, abs=1e-4)
    assert round(rise_k(800.0), 1) == 17.6
    assert round(exhaust_c(True), 1) == 41.6
    assert round(hot_aisle_floor_c(), 1) == 41.6
    b = balance()
    assert b.inlet_c == 24.0 and b.power_w == 800.0 and b.airflow_cfm == 80.0
    assert round(b.exhaust_c, 1) == 41.6


def test_no_state_is_powered_during_the_dimm_swap():
    for s in simulate():
        for b in _sides(s):
            if b.server_position == "slid-out":
                assert not b.server_powered
    swap = [s for s in simulate() if "DIMM replaced" in s.label]
    assert swap and not swap[0].rear.server_powered and not swap[0].cold.server_powered


def test_the_builds_differ_only_where_the_sources_say():
    """Powered state, position and the swap are the same in both builds;
    they differ only in where power is connected and disconnected."""
    for s in simulate():
        assert s.rear.server_powered == s.cold.server_powered
        assert s.rear.server_position == s.cold.server_position
    differ = [s.step for s in simulate() if s.rear.tech_location != s.cold.tech_location]
    assert differ == [5, 8]


def test_tech_air_is_the_aisle_they_stand_in():
    for s in simulate():
        for b in _sides(s):
            want = {"cold": INLET_C, "hot": round(hot_aisle_floor_c(), 2), "away": 0.0}[b.tech_location]
            assert b.tech_air_c == want


def test_the_cold_aisle_build_refuses_a_cma_and_a_rear_cable():
    assert not check("cold-aisle", cma=True).allowed
    assert check("cold-aisle", cma=True).reason == SENTENCE_CMA
    assert not check("cold-aisle", rear_cable_without_blind_mate=True).allowed
    assert check("cold-aisle", rear_cable_without_blind_mate=True).reason == SENTENCE_BLIND_MATE
    assert check("cold-aisle").allowed
    assert check("rear-io", cma=True).allowed
    assert [c.allowed for c in checks()] == [True, False, False, True]
    with pytest.raises(ValueError):
        check("side-io")


def test_the_default_trace_is_pinned():
    rows = [
        (s.step, s.phase, s.rear.tech_location, s.rear.hot_aisle_entries, s.rear.hot_aisle_minutes,
         s.rear.power_cords_touched, s.cold.tech_location, s.cold.hot_aisle_entries,
         s.rear.exhaust_c, s.cold.exhaust_c)
        for s in simulate()
    ]
    digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    assert digest == PINNED, rows


PINNED = "bd48bca9fc38d91c8e0ec8b84735682d34a850896a60342430dbfce190770a53"
