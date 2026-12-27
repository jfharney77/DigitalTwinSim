"""DCI-093: the kinetic battery with series resistance, and the generator.

Two kinds of pin, kept apart on purpose:

* ``ILLUSTRATIVE`` reproduces the spec's worked tables with the spec's own
  illustrative constants (c 0.46, k 0.32 /h, r_spec 0.05 Ohm Ah, 0.76 capacity
  read as 1.6 x resistance). They check the solver, not the battery.
* The engine runs on the constants in ``constants.py``: c and k fitted to the
  CSB HR1234W constant-current table, the resistance read from the same
  datasheet. ``test_calibration_*`` checks them against that datasheet.
"""

from __future__ import annotations

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

import app.battery as bat
from app.constants import value as C
from app.engine import (
    generator_demand_s,
    generator_plan,
    make_cell,
    simulate,
)
from app.models import GeneratorConfig, Scenario, SimEvent
from app.presets import GUIDED_SCENARIOS, OLD_BATTERIES, BALANCED, _loads
from app.validation import validate
from twinkit.proptest import property_settings
from twinkit.testing import assert_engine_is_pure


def illustrative(wh: float, frac: float, r_mult: float) -> bat.Cell:
    q = wh / 48.0
    return bat.Cell(q_ah=q * frac, c=0.46, k_per_h=0.32, e_full=2.15, e_empty=1.95,
                    v_cut=1.70, r_ohm=0.05 / q * r_mult)


def p_cell(watts: float) -> float:
    return watts / (0.93 * 24)


# Nameplate Wh, load W, capacity, R multiple -> minutes, how it ends.
ILLUSTRATIVE = [
    (2000, 1000, 1.00, 1.0, 69.5, "empty"),
    (2000, 2000, 1.00, 1.0, 29.7, "empty"),
    (2000, 4000, 1.00, 1.0, 13.4, "empty"),
    (2000, 2000, 0.76, 1.6, 21.4, "empty"),
    (2000, 4000, 0.76, 1.6, 9.6, "empty"),
    (500, 1000, 1.00, 1.0, 13.4, "empty"),
    (500, 1000, 0.76, 1.6, 9.6, "empty"),
    (500, 2000, 1.00, 1.0, 5.9, "cutoff"),
    (500, 2000, 0.76, 1.0, 4.5, "cutoff"),
    (500, 2000, 0.76, 1.6, 1.0, "cutoff"),
    (500, 4000, 1.00, 1.0, 0.0, "cutoff"),
    (500, 4000, 0.76, 1.6, 0.0, "collapse"),
]


@pytest.mark.parametrize("wh,load,frac,rm,minutes,why", ILLUSTRATIVE)
def test_the_spec_runtime_table_with_its_illustrative_constants(wh, load, frac, rm, minutes, why):
    cell = illustrative(wh, frac, rm)
    for dt in (0.5, 1.0):
        t, reason = bat.runtime_forward(cell, bat.full(cell), p_cell(load), dt)
        assert round(t / 60.0, 1) == minutes and reason == why


def test_the_spec_rate_capacity_table():
    cell = illustrative(100.0, 1.0, 1.0)
    for c_rate, minutes, frac in [(0.05, 1145, 0.954), (0.1, 545, 0.909), (0.25, 186, 0.776),
                                  (0.6, 60, 0.603), (1, 33, 0.542), (2, 15, 0.499),
                                  (4, 7, 0.479)]:
        h = bat.capacity_at_current(cell, c_rate * cell.q_ah)
        assert round(h * 60) == minutes
        assert round(h * c_rate, 3) == frac


def _run_to_stop(cell, state, p):
    while True:
        nxt, _, _, reason = bat.tick(cell, state, p, 1.0)
        if reason == "empty":
            return nxt
        if reason:
            return state
        state = nxt


@pytest.mark.parametrize("load,rest_min,extra_min,left_pct", [
    (4000, 2, 0.3, 49), (4000, 10, 1.3, 45), (4000, 30, 3.1, 38), (2000, 30, 6.5, 35),
])
def test_recovery_after_a_rest(load, rest_min, extra_min, left_pct):
    """A pack that stopped at 4 kW still holds half its charge; a rest lets
    the bound well refill the available one. The spec's charge column is
    matched to within 1 point (its script stepped differently)."""
    cell = illustrative(2000, 1.0, 1.0)
    p = p_cell(load)
    stopped = _run_to_stop(cell, bat.full(cell), p)
    rested = bat.kibam_step(cell, stopped, 0.0, rest_min * 60.0)
    assert abs((rested.y1 + rested.y2) - (stopped.y1 + stopped.y2)) < 1e-9
    t, _ = bat.runtime_forward(cell, rested, p, 1.0)
    assert round(t / 60.0, 1) == extra_min
    second = _run_to_stop(cell, rested, p)
    assert abs(100 * (second.y1 + second.y2) / cell.q_ah - left_pct) <= 1.0


def test_the_smaller_root_delivers_the_power_and_max_power_is_e_squared_over_4r():
    cell = illustrative(500, 0.76, 1.6)
    s = bat.full(cell)
    e = bat.ocv(cell, s)
    i = bat.constant_power_current(cell, s, 60.0)
    assert abs((e - cell.r_ohm * i) * i - 60.0) < 1e-9
    big = (e + math.sqrt(e * e - 4 * cell.r_ohm * 60.0)) / (2 * cell.r_ohm)
    assert i < big
    pmax = bat.max_power_cell(cell, s)
    assert abs(pmax - e * e / (4 * cell.r_ohm)) < 1e-12
    assert bat.constant_power_current(cell, s, pmax * 1.0001) is None


# --- The constants the engine runs on ------------------------------------------

CSB_1V70 = [(10, 23.6), (15, 17.4), (20, 13.8), (30, 10.1), (60, 5.80), (90, 4.11)]


def csb_cell(v_cut: float = C("end_voltage_v")) -> bat.Cell:
    """One HR1234W cell: 8.5 Ah (20 h rate), 19 mOhm per six-cell block."""
    return bat.Cell(q_ah=8.5, c=C("kibam_c"), k_per_h=C("kibam_k_per_h"),
                    e_full=C("ocv_full_v"), e_empty=C("ocv_empty_v"), v_cut=v_cut,
                    r_ohm=C("r_spec_ohm_ah") / 8.5)


def cc_minutes(cell: bat.Cell, amps: float) -> float:
    state, t = bat.full(cell), 0.0
    while True:
        if bat.ocv(cell, state) - cell.r_ohm * amps < cell.v_cut:
            return t / 60
        state = bat.kibam_step(cell, state, amps, 5.0)
        t += 5.0
        if state.y1 <= 0:
            return t / 60


def test_calibration_against_the_csb_constant_current_table():
    """The fit: every row within 6% (RMS 3.5%) of the datasheet's minutes."""
    cell = csb_cell()
    errs = [math.log(cc_minutes(cell, a) / m) for m, a in CSB_1V70]
    assert max(abs(e) for e in errs) < 0.06
    assert math.sqrt(sum(e * e for e in errs) / len(errs)) < 0.036


def test_calibration_against_the_csb_constant_power_rating():
    """Not used in the fit: 34.3 W per cell for 15 min to 1.67 V/cell. The
    model gives 14.9 min, within the spec's 15% tolerance. (Its 5-minute
    rating, 73 W, comes out 6.2 min: the model runs 24% long there.)"""
    cell = csb_cell(1.67)
    t, _ = bat.runtime_forward(cell, bat.full(cell), 34.3, 1.0)
    assert abs(t / 60 / 15.0 - 1.0) < 0.15


def test_half_the_load_gives_more_than_twice_the_runtime():
    """The 2,000 Wh tier, new, at 1, 2 and 4 kW on the engine's constants."""
    cfg = BALANCED.model_copy(update={"ups_nameplate_wh": 2000, "ups_age_years": 0})
    cell = make_cell(cfg, 1.0)
    n, eta = C("cells_per_string"), C("inverter_efficiency")
    mins = [bat.runtime_forward(cell, bat.full(cell), w / (eta * n), 1.0)[0] / 60
            for w in (1000, 2000, 4000)]
    assert mins[0] > 2 * mins[1] > 4 * mins[2]


# --- Properties -------------------------------------------------------------------

LOAD = st.floats(200, 6000)
FRAC = st.floats(0.3, 1.0)


@property_settings(40)
@given(LOAD, st.floats(1.05, 2.0), FRAC)
def test_runtime_falls_with_load_and_with_age(load, more, frac):
    young = make_cell(OLD_BATTERIES, frac)
    older = make_cell(OLD_BATTERIES, max(0.1, frac - 0.1))
    p = load / (C("inverter_efficiency") * C("cells_per_string"))
    t1, _ = bat.runtime_forward(young, bat.full(young), p, 5.0)
    t2, _ = bat.runtime_forward(young, bat.full(young), p * more, 5.0)
    t3, _ = bat.runtime_forward(older, bat.full(older), p, 5.0)
    assert t2 <= t1 and t3 <= t1


@property_settings(40)
@given(LOAD, st.floats(0, 3600))
def test_delivered_charge_never_exceeds_q_and_rest_never_adds_charge(load, rest):
    cell = make_cell(OLD_BATTERIES, 0.76)
    p = load / (C("inverter_efficiency") * C("cells_per_string"))
    state, delivered = bat.full(cell), 0.0
    for _ in range(2):
        while True:
            nxt, i, _, reason = bat.tick(cell, state, p, 1.0)
            if reason in ("cutoff", "collapse"):
                break
            got = (state.y1 + state.y2) - (nxt.y1 + nxt.y2)
            # Never more than the current drawn for the step; less only on
            # the step that empties the well (the rest was never there).
            assert got <= i / 3600.0 + 1e-12
            delivered += got
            state = nxt
            if reason == "empty":
                break
        before = state.y1 + state.y2
        state = bat.kibam_step(cell, state, 0.0, rest)
        assert abs(state.y1 + state.y2 - before) < 1e-9
    assert delivered <= cell.q_ah + 1e-9
    assert abs(delivered - (cell.q_ah - state.y1 - state.y2)) < 1e-6


def test_the_linear_model_is_the_limit():
    """c -> 1, k -> infinity, R -> 0: runtime -> Ah x volts / power, which is
    the linear model once the cell voltage is held flat."""
    cell = bat.Cell(q_ah=10.0, c=0.999999, k_per_h=1e6, e_full=2.0, e_empty=2.0,
                    v_cut=1.0, r_ohm=1e-9)
    t, reason = bat.runtime_forward(cell, bat.full(cell), 20.0, 1.0)
    assert reason == "empty"
    assert abs(t - 10.0 * 2.0 / 20.0 * 3600) <= 2.0


def test_battery_module_is_pure():
    assert_engine_is_pure(bat)


# --- The engine ---------------------------------------------------------------------

def kibam(cfg, **kw):
    return cfg.model_copy(update={"battery_model": "kibam", **kw})


def test_linear_is_the_default_and_carries_no_new_fields():
    trace, _, summary = simulate(Scenario(config=OLD_BATTERIES, duration_s=60,
                                          events=[SimEvent(at_s=10, action="utility-fail")]))
    row = trace[-1].model_dump(by_alias=True)
    assert "cellVoltage" not in row and "generatorState" not in row
    assert "runtimeKibamMin" not in summary.model_dump(by_alias=True)


def test_old_batteries_on_the_kinetic_model():
    """The hinge case on the engine's constants: the panel 13.9 min, the
    linear model 10.6, the kinetic model 4.43, and the trace survives that."""
    sc = Scenario(config=kibam(OLD_BATTERIES), duration_s=900,
                  events=[SimEvent(at_s=60, action="utility-fail")])
    trace, log, summary = simulate(sc)
    assert summary.predicted_runtime_min_at_failure == 13.9
    assert summary.runtime_linear_min == 10.6
    assert summary.runtime_kibam_min == 4.43
    assert abs(summary.actual_runtime_min_survived - 4.43) <= 0.05
    dark = next(s for s in trace if not s.rack_powered)
    assert dark.end_reason in ("cutoff", "empty")
    on = [s for s in trace if s.on_battery]
    # Constant power: volts fall, amps rise, every tick.
    assert all(b.cell_voltage <= a.cell_voltage + 1e-9 for a, b in zip(on, on[1:]))
    assert all(b.battery_current_a >= a.battery_current_a - 1e-9 for a, b in zip(on, on[1:]))
    # The battery identity still holds: battery output x inverter efficiency.
    for s in on:
        assert abs(s.battery_output_w * C("inverter_efficiency") - s.pdu_input_w) < 0.2
    # The forward run counts down one second a tick along the discharge.
    assert abs(on[0].actual_runtime_min - 4.43) <= 0.04
    assert abs(on[60].actual_runtime_min - (on[0].actual_runtime_min - 1.0)) <= 0.02


def test_max_power_matches_e_squared_over_4r_and_a_bigger_load_collapses_on_transfer():
    loads = _loads(*[(f"S{i}", 2000, "ABC"[i % 3]) for i in range(8)])
    cfg = kibam(OLD_BATTERIES, loads=loads, breaker_amps=32)
    trace, log, summary = simulate(Scenario(config=cfg, duration_s=30,
                                            events=[SimEvent(at_s=5, action="utility-fail")]))
    cell = make_cell(cfg, summary.battery_capacity_fraction)
    first = trace[0]
    expect = bat.max_power_cell(cell, bat.full(cell)) * C("cells_per_string") * C("inverter_efficiency")
    assert abs(first.max_power_w - expect) / expect < 0.001
    assert 16000 > first.max_power_w
    assert not trace[5].rack_powered and trace[5].end_reason == "collapse"
    assert summary.actual_runtime_min_survived == 0.0
    assert any("maximum power" in e.message for e in log)
    assert any(v.rule_id == "battery-power" and v.level == "warning"
               for v in validate(Scenario(config=cfg)))


def test_generator_demands_are_10_s_and_75_s():
    first = GeneratorConfig(ats_transfer_s=0, walk_in_s=0)
    worst = GeneratorConfig(fails_first_attempts=2, ats_transfer_s=0, walk_in_s=0)
    assert generator_plan(first) == (10, 10)
    assert generator_plan(worst) == (75, 75)
    assert generator_demand_s(first) == 10 and generator_demand_s(worst) == 75
    locked = GeneratorConfig(fails_first_attempts=3)
    assert generator_plan(locked) == (None, 75)
    assert generator_demand_s(GeneratorConfig(fails_first_attempts=2)) == 79.5


def test_the_guided_generator_scenario():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "will-it-last-until-the-generator")
    trace, log, summary = simulate(g.scenario)
    assert summary.ride_through_margin_s == 186.5
    assert not summary.rack_went_dark
    states = {s.t: s.generator_state for s in trace}
    assert states[59] == "off" and states[60] == "cranking" and states[80] == "resting"
    assert states[134] == "cranking" and states[135] == "running" and states[137] == "transferred"
    # After the walk-in the generator carries the rack and recharges the pack.
    s = trace[200]
    assert not s.on_battery and s.battery_output_w == 0 and s.charge_draw_w > 0
    assert s.ac_input_w > s.pdu_input_w


def test_a_negative_margin_goes_dark_on_the_right_tick():
    """Locked out after 75 s with a pack that lasts 4.43 min: dark when the
    battery stops. And a pack that cannot last the crank: dark before the
    generator is ready, with the margin negative."""
    cfg = kibam(OLD_BATTERIES, generator=GeneratorConfig(fails_first_attempts=3))
    trace, _, summary = simulate(Scenario(config=cfg, duration_s=600,
                                          events=[SimEvent(at_s=60, action="utility-fail")]))
    assert summary.rack_went_dark and summary.ride_through_margin_s is None
    assert trace[200].generator_state == "locked out"
    loads = _loads(*[(f"S{i}", 1500, "ABC"[i % 3]) for i in range(4)])
    cfg = kibam(OLD_BATTERIES, loads=loads, ups_age_years=7,
                generator=GeneratorConfig(fails_first_attempts=2))
    trace, _, summary = simulate(Scenario(config=cfg, duration_s=300,
                                          events=[SimEvent(at_s=60, action="utility-fail")]))
    margin = summary.ride_through_margin_s
    assert margin is not None and margin < 0
    dark_t = next(s.t for s in trace if not s.rack_powered)
    survived = round(summary.runtime_kibam_min * 60)
    assert abs(dark_t - (60 + survived)) <= 1
    assert dark_t < 60 + 75
    # When the generator takes over, the rack comes back.
    assert trace[-1].rack_powered


def test_lithium_keeps_the_linear_model():
    cfg = kibam(OLD_BATTERIES, ups_chemistry="lithium")
    trace, _, summary = simulate(Scenario(config=cfg, duration_s=60))
    assert trace[0].cell_voltage is None and summary.runtime_kibam_min is None
    assert any(v.rule_id == "battery-model" for v in validate(Scenario(config=cfg)))
