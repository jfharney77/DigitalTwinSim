"""The shared-power-cap scenario: MIG walls off SMs and memory, not watts.

The wattage per unit of work and the linear power-to-clock relation are
estimates; these tests hold the arithmetic that follows from them."""

from __future__ import annotations

import itertools
from fractions import Fraction

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    DOWN,
    IDLE_W,
    MAX_W,
    SIZES,
    _script,
    clock_factor,
    dynamic_watts,
    run_script,
    simulate,
)
from app.leveling import leveled
from app.main import app as api
from app.scenarios import (
    HOT_INTENSITY,
    POWER_PHASE_ORDER,
    POWER_SCENARIO,
    POWER_SCENARIO_ID,
    simulate_shared_power_cap,
    simulate_uncontained_error,
)
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

TRACE = simulate_shared_power_cap()
BY_PHASE = {s.phase: s for s in TRACE}
POWER_FIELDS = {
    "clock_factor", "dynamic_watts_demanded", "disturbed_by", "intensities",
    "lost_units",
}


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=POWER_PHASE_ORDER, anatomy=ANATOMY))
    assert_deterministic(simulate_shared_power_cap)
    assert [s.phase for s in TRACE] == POWER_PHASE_ORDER


def test_the_other_traces_carry_no_power_fields():
    for s in simulate() + simulate_uncontained_error():
        assert not POWER_FIELDS & set(type(s).model_fields)


def test_the_default_intensity_never_binds_the_cap():
    """Factor 1 at any load the walls allow, so the other traces are unmoved."""
    loads = [range(0, size + 1, 25) for size in SIZES]
    for delivered in itertools.product(*loads):
        assert clock_factor(list(delivered)) == 1
    assert run_script(_script()) == simulate()
    for s in run_script(_script(), power=True):
        assert s.clock_factor == 1 and s.disturbed_by is None


def test_at_nominal_intensity_the_gpu_is_exactly_at_the_cap():
    s = BY_PHASE["full"]
    assert s.delivered_units == SIZES and s.delivered_total == 700
    assert s.gpu_watts == MAX_W and s.clock_factor == 1
    assert s.neighbours_disturbed == 0


def test_the_capped_step():
    s = BY_PHASE["capped"]
    assert s.gpu_watts == MAX_W == 700
    assert s.neighbours_disturbed == 3
    assert s.dynamic_watts_demanded == 697.1
    assert s.clock_factor == 0.875
    assert s.delivered_units == [175, 175, 175, 87.5]
    assert s.delivered_total == 612.5
    assert s.lost_units == [25, 25, 25, 12.5]
    assert s.disturbed_by == "power"
    # Time-slicing meets the same cap, on the twin's averaging.
    assert s.cf_delivered_units == s.delivered_units
    assert s.cf_neighbours_disturbed == 3
    # What the cap takes is not idle capacity a wall is hoarding.
    assert s.idle_capacity_stranded_percent == 0


def test_every_delivery_is_scaled_by_the_same_factor():
    for s in TRACE:
        for i in range(4):
            full = 0 if s.instance_phases[i] in DOWN else min(s.demand_units[i], SIZES[i])
            assert s.delivered_units[i] == full * s.clock_factor
            assert s.delivered_units[i] + s.lost_units[i] == full


def test_power_is_named_only_when_the_factor_is_below_one():
    for s in TRACE:
        assert (s.disturbed_by == "power") == (s.clock_factor < 1), s.phase
        assert s.disturbed_by in (None, "power")


def test_removing_the_hot_tenant_restores_the_others_exactly():
    before, moved = BY_PHASE["full"], BY_PHASE["moved"]
    assert moved.demand_units[1] == 0 and moved.clock_factor == 1
    for i in (0, 2, 3):
        assert moved.delivered_units[i] == before.delivered_units[i]
    assert moved.neighbours_disturbed == 0
    assert moved.gpu_watts == IDLE_W + round(610 * 500 / 700) == 526


def test_the_lower_rate_fits_the_cap_exactly():
    s = BY_PHASE["derated"]
    assert s.demand_units == s.delivered_units == [175, 175, 175, 87.5]
    assert dynamic_watts(s.delivered_units, HOT_INTENSITY) == Fraction(MAX_W - IDLE_W)
    assert s.clock_factor == 1 and s.gpu_watts == MAX_W
    assert s.neighbours_disturbed == 0


def test_the_slice_ledger_never_moves():
    for s in TRACE:
        assert (s.memory_slices_allocated, s.sm_slices_allocated) == (8, 7)


def test_the_scenario_is_served_with_its_fields():
    client = TestClient(api)
    body = client.get(f"/api/slice?scenario={POWER_SCENARIO_ID}").json()
    step = body["trace"][1]
    assert step["clockFactor"] == 0.875
    assert step["dynamicWattsDemanded"] == 697.1
    assert step["disturbedBy"] == "power"
    assert step["deliveredUnits"] == [175, 175, 175, 87.5]
    assert "clockFactor" not in client.get("/api/slice").json()["trace"][0]


def test_the_copy_separates_the_cap_from_the_estimates():
    basis = POWER_SCENARIO.basis
    assert "twin's reading" in basis and "Estimates" in basis
    assert "say nothing about power or clocks" in basis
    known = {s.url for s in ANATOMY.sources}
    assert POWER_SCENARIO.sources and {s.url for s in POWER_SCENARIO.sources} <= known


def test_the_prose_has_five_distinct_levels():
    for s in TRACE:
        texts = [leveled(s, level).description for level in range(1, 6)]
        assert len(set(texts)) == 5, s.phase
        assert len(texts[0]) > len(texts[4]), s.phase
