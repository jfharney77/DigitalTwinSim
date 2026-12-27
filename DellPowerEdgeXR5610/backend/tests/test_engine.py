"""Full-trace invariants for the PowerEdge XR5610 order engine."""

from __future__ import annotations

import pytest

import app.engine
from app.anatomy import ANATOMY
from app.engine import parts_above, simulate
from app.rules import BUILDS, CHASSIS, ceiling
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASE_ORDER = ["order", "rack", "power-on", "warm", "filter"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _orders():
    for b in BUILDS:
        for ch in CHASSIS:
            if ceiling(BUILDS[b].parts, ch).limit_c is not None:
                yield ch, b


def test_trace_invariants_for_every_order():
    for ch, b in _orders():
        assert_trace_invariants(simulate(ch, b), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(app.engine)


def test_nothing_runs_above_its_line_on_any_step_of_any_order():
    for ch, b in _orders():
        for s in simulate(ch, b):
            assert s.parts_running_above_their_line == 0, (ch, b, s.step)
            assert s.ambient_c <= s.ceiling_c or not s.chassis_chosen


def test_the_rear_chassis_above_40_with_l4s_runs_a_part_over_its_line():
    b = BUILDS["inference"].parts
    assert parts_above(b, "rear", 40.0) == []
    assert parts_above(b, "rear", 41.0) == ["nvidia-l4"]
    assert parts_above(b, "rear", 50.0) == ["nvidia-l4"]
    assert parts_above(b, "front", 50.0) == []


def test_default_trace_warms_to_50_and_counts_the_rear_chassis_beside_it():
    t = simulate()
    last_warm = [s for s in t if s.phase == "warm"][-1]
    assert last_warm.ambient_c == 50.0 and last_warm.parts_at_their_line == ["nvidia-l4"]
    assert [s.other_chassis_parts_above_their_line for s in t if s.phase == "warm"] == [0, 0, 1, 1]
    assert all(s.orientation_cost_c == 10.0 for s in t)


def test_the_chassis_is_chosen_once_and_never_changes():
    t = simulate()
    assert not t[0].chassis_chosen and t[0].chassis == ""
    assert {s.chassis for s in t[1:]} == {"front"}
    s = t[1]
    assert (s.ceiling_c, s.other_ceiling_c, s.binding_parts) == (50.0, 40.0, ["nvidia-l4"])
    assert max(t, key=lambda x: x.cycle_cost).step == 1


def test_the_supplies_are_a_pair_on_minus_48_v_dc_from_power_on():
    for s in simulate():
        if s.phase in ("power-on", "warm", "filter"):
            assert s.feed == "-48 V DC" and s.psus_online == 2


def test_the_filter_sensor_belongs_to_the_front_chassis():
    assert simulate("front")[-1].filter_change_due
    assert not simulate("rear")[-1].filter_change_due


def test_bad_orders_are_refused():
    with pytest.raises(ValueError):
        simulate("sideways")
    with pytest.raises(KeyError):
        simulate("front", "no-such-build")
