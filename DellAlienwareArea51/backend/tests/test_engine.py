"""Full-trace invariants for the Area-51 airflow engine: assert over the
whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import math

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    AIR_W_PER_CFM_K,
    CPU_PPT_W,
    CPU_TDP_W,
    EXHAUST_FANS,
    FANS,
    FULL_SPEED_CFM,
    GPU_PEAK_W,
    INTAKE_FANS,
    LAYOUTS,
    PEAK_HEAT_W,
    VENT_K,
    VENT_SHARE,
    airflow,
    bank_cfm,
    exhaust_rise,
    layout_row,
    layouts,
    pressure,
    simulate,
    vent_split,
)
from app.models import AirflowState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "spinup", "boot", "idle", "load", "ramp", "peak", "soak", "cooldown",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}


def _at(phase: str) -> AirflowState:
    return next(s for s in simulate() if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counters ------------------------------------------------------

def test_no_fan_ever_blows_out():
    """exhaustFans is zero on every step, and the zero is a count of the fan
    table, not a literal."""
    assert EXHAUST_FANS == sum(f.count for f in FANS if f.direction == "out") == 0
    assert INTAKE_FANS == sum(f.count for f in FANS) == 7
    for s in simulate():
        assert s.exhaust_fans == 0, s.label
        assert s.intake_fans_running in (0, INTAKE_FANS)
        assert (s.intake_fans_running > 0) == (s.fan_percent > 0)


def test_the_model_refuses_an_exhaust_fan_or_unfiltered_air():
    base = simulate()[6].model_dump()
    with pytest.raises(ValidationError):
        AirflowState(**{**base, "exhaust_fans": 1})
    with pytest.raises(ValidationError):
        AirflowState(**{**base, "unfiltered_intake_cfm": 5})


def test_intake_equals_exhaust_on_every_step():
    """The ledger, exactly: three fan banks in, two passive vents out."""
    for s in simulate():
        assert s.intake_cfm == s.front_cfm + s.bottom_cfm + s.top_cfm, s.label
        assert s.exhaust_cfm == s.rear_vent_cfm + s.slot_vent_cfm, s.label
        assert s.intake_cfm == s.exhaust_cfm, s.label


def test_each_bank_term_is_that_banks_flow_at_the_steps_fan_speed():
    by_id = {f.id: f for f in FANS}
    for s in simulate():
        assert s.front_cfm == bank_cfm(by_id["fans-front"], s.fan_percent)
        assert s.bottom_cfm == bank_cfm(by_id["fans-bottom"], s.fan_percent)
        assert s.top_cfm == bank_cfm(by_id["fans-top"], s.fan_percent)
        assert s.intake_cfm <= FULL_SPEED_CFM


def test_no_air_enters_unfiltered_and_the_reason_is_the_pressure():
    """Unfiltered intake is zero because the case is above room pressure on
    every step where air moves, so every leak is an outward one."""
    for s in simulate():
        assert s.unfiltered_intake_cfm == 0
        if s.intake_cfm > 0:
            assert s.pressure_pa > 0, s.label
        else:
            assert s.pressure_pa == 0


def test_the_pressure_is_the_one_that_makes_the_vents_pass_the_intake():
    """Not a setting: each vent, as an orifice at the step's pressure, passes
    its share of the flow, and together they pass all of it."""
    assert math.isclose(sum(VENT_SHARE.values()), 1.0)
    for s in simulate():
        assert s.pressure_pa == pressure(s.intake_cfm)
        exact = (s.intake_cfm / VENT_K) ** 2
        through = {vid: share * VENT_K * math.sqrt(exact) for vid, share in VENT_SHARE.items()}
        assert abs(through["rear-vent"] - s.rear_vent_cfm) <= 1
        assert abs(through["slot-vent"] - s.slot_vent_cfm) <= 1
        assert math.isclose(sum(through.values()), s.intake_cfm, abs_tol=1e-6)


def test_pressure_rises_with_the_square_of_the_flow_and_peaks_in_the_soak():
    trace = simulate()
    moving = [s for s in trace if s.intake_cfm > 0]
    for a in moving:
        for b in moving:
            if a.intake_cfm < b.intake_cfm:
                assert a.pressure_pa < b.pressure_pa
    assert max(trace, key=lambda s: s.pressure_pa).phase == "soak"
    assert min(moving, key=lambda s: s.pressure_pa).phase == "idle"


def test_vent_split_always_sums_to_the_whole():
    for q in range(0, FULL_SPEED_CFM + 1, 7):
        parts = vent_split(q)
        assert sum(parts.values()) == q
        assert set(parts) == set(VENT_SHARE)


# --- the heat ledger --------------------------------------------------------

def test_heat_is_the_sum_of_its_three_terms_and_within_published_limits():
    for s in simulate():
        assert s.heat_watts == s.cpu_watts + s.gpu_watts + s.rest_watts
        assert s.cpu_watts <= CPU_PPT_W
        assert s.gpu_watts <= GPU_PEAK_W
        assert s.heat_watts <= PEAK_HEAT_W


def test_exhaust_rise_is_heat_over_what_the_air_can_carry():
    assert math.isclose(AIR_W_PER_CFM_K, 0.569, abs_tol=0.001)
    for s in simulate():
        if s.intake_cfm:
            want = s.heat_watts / (AIR_W_PER_CFM_K * s.intake_cfm)
            assert abs(s.exhaust_rise_c - want) <= 0.05, s.label
            assert s.exhaust_rise_c == exhaust_rise(s.heat_watts, s.intake_cfm)
        else:
            assert s.exhaust_rise_c == 0
    assert exhaust_rise(500, 0) == 0


def test_no_heat_without_airflow():
    """Air moves before there is heat to remove, and on every step that
    releases heat."""
    trace = simulate()
    assert trace[0].heat_watts == 0 and trace[0].intake_cfm == 0
    for s in trace[1:]:
        assert s.heat_watts > 0 and s.intake_cfm > 0, s.label
    assert _at("spinup").step < _at("boot").step


def test_the_peak_is_the_cards_limit_and_the_soak_holds_it():
    peak, soak = _at("peak"), _at("soak")
    assert peak.gpu_watts == GPU_PEAK_W and peak.cpu_watts == CPU_TDP_W
    assert peak.heat_watts == PEAK_HEAT_W == max(s.heat_watts for s in simulate())
    assert soak.heat_watts == peak.heat_watts
    # fans follow temperature, so they keep rising after the heat has levelled
    assert soak.fan_percent > peak.fan_percent
    assert soak.exhaust_rise_c < peak.exhaust_rise_c
    assert soak.intake_cfm == max(s.intake_cfm for s in simulate())


def test_the_processor_peaks_while_the_game_loads_not_while_it_plays():
    load = _at("load")
    assert load.cpu_watts == CPU_PPT_W == max(s.cpu_watts for s in simulate())
    assert load.gpu_watts < _at("ramp").gpu_watts < _at("peak").gpu_watts


def test_the_heat_soak_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.count(max(costs)) == 1
    assert trace[costs.index(max(costs))].phase == "soak"
    gaps = [b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])]
    assert trace[gaps.index(max(gaps)) + 1].phase == "soak"


def test_the_fans_run_on_after_the_load_is_gone():
    cool = _at("cooldown")
    assert cool.heat_watts < _at("peak").heat_watts / 5
    assert cool.fan_percent > _at("idle").fan_percent
    assert cool.pressure_pa > 0 and cool.exhaust_fans == 0


# --- what is lit ------------------------------------------------------------

def test_whenever_air_moves_every_fan_filter_and_vent_is_lit():
    for s in simulate():
        air = {r for r in s.active_regions if KIND[r] in ("fan", "filter", "vent")}
        want = {r.id for r in ANATOMY.regions if r.kind in ("fan", "filter", "vent")}
        assert air == (want if s.intake_cfm else set()), s.label


def test_the_radiator_lights_only_once_the_processor_is_loaded():
    for s in simulate():
        if "radiator" in s.active_regions:
            assert s.step >= _at("load").step
    assert "radiator" in _at("load").active_regions
    assert "gpu" in _at("peak").active_regions and "cpu" in _at("peak").active_regions


def test_the_peak_lights_the_whole_map():
    assert set(_at("peak").active_regions) == {r.id for r in ANATOMY.regions}


# --- the counterfactuals ----------------------------------------------------

def test_the_general_balance_closes_for_any_fans():
    for fan_in in range(0, 600, 37):
        for fan_out in range(0, 600, 41):
            bal = airflow(fan_in, fan_out)
            assert fan_in + bal["unfiltered_in_cfm"] == fan_out + bal["passive_out_cfm"]
            assert bal["unfiltered_in_cfm"] == 0 or bal["passive_out_cfm"] == 0
            if fan_in > fan_out:
                assert bal["pressure_pa"] >= 0 and bal["unfiltered_in_cfm"] == 0
            if fan_in < fan_out:
                assert bal["pressure_pa"] <= 0 and bal["unfiltered_in_cfm"] > 0


def test_layouts_as_built_is_the_trace_at_full_speed():
    rows = {r.id: r for r in layouts()}
    built = rows["as-built"]
    assert built.built and [r.id for r in layouts() if r.built] == ["as-built"]
    assert (built.intake_fans, built.exhaust_fans) == (INTAKE_FANS, 0)
    assert built.fan_in_cfm == FULL_SPEED_CFM == built.passive_out_cfm
    assert built.unfiltered_in_cfm == 0 and built.positive


def test_adding_a_rear_fan_leaves_the_case_positive():
    """The reviewer's experiment: one more fan, still no unfiltered air."""
    row = {r.id: r for r in layouts()}["add-rear-fan"]
    assert row.exhaust_fans == 1 and row.positive
    assert row.unfiltered_in_cfm == 0
    assert row.fan_out_cfm + row.passive_out_cfm == row.fan_in_cfm
    assert row.passive_out_cfm > row.fan_out_cfm  # pressure still does most of it


def test_turning_fans_round_goes_negative_and_draws_unfiltered_air():
    """The contrast the as-built trace cannot show."""
    row = {r.id: r for r in layouts()}["flipped"]
    assert not row.positive and row.pressure_pa < 0
    assert row.unfiltered_in_cfm == row.fan_out_cfm - row.fan_in_cfm > 0
    assert row.passive_out_cfm == 0


def test_layout_rows_are_computed_from_their_fans():
    for layout in LAYOUTS:
        row = layout_row(layout)
        assert row.intake_fans + row.exhaust_fans == sum(n for n, _, _ in layout.fans)
        assert row.fan_in_cfm + row.unfiltered_in_cfm == row.fan_out_cfm + row.passive_out_cfm
