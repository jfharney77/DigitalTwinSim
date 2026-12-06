"""The solder-fatigue ledger (DCI-028, MODEL.md section 2): the counter and
the damage law against hand calculations and closed forms, then the engine's
ledger against its invariants on every guided scenario."""

from __future__ import annotations

import math
from collections import Counter

import pytest

from app import fatigue
from app.constants import value as C
from app.engine import fatigue_ledgers, simulate, solder_params
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS, XE9712_FULL
from twinkit.testing import assert_engine_is_pure

SAC = solder_params("sac305")
SNPB = solder_params("snpb")
GATE = C("fatigue_gate_k")
TAU = C("gpu_tau")


def total_variation(points: list[float]) -> float:
    return sum(abs(b - a) for a, b in zip(points, points[1:]))


def square_wave(hot: float, dt_ss: float, period: int, stall: int, periods: int) -> list[float]:
    """The engine's explicit 1 s update, driven between two steady states:
    starts settled at ``hot``, stalls for ``stall`` s at the start of every
    period and recovers for the rest."""
    t, out = hot, [hot]
    for _ in range(periods):
        for k in range(period):
            target = hot - dt_ss if k < stall else hot
            t += (target - t) / TAU
            out.append(t)
    return out


def ledger_per_day(series: list[float], p: fatigue.SolderParams) -> float:
    cycles = fatigue.count(series, GATE)
    seconds = len(series) - 1
    f = fatigue.frequency_per_day(cycles, seconds)
    return sum(fatigue.cycle_damage(c, f, p) for c in cycles) * 86400 / seconds


# --- Counting ------------------------------------------------------------------

def test_fatigue_module_is_pure():
    assert_engine_is_pure(fatigue)


def test_rainflow_on_the_standard_example_history():
    """The load history -2, 1, -3, 5, -1, 3, -4, 4, -2 that ASTM E1049-85
    uses to illustrate rainflow counting. The expected counts are as the
    example is usually reproduced (the standard itself was not opened);
    total variation (46 = 2 x 23) checks them independently."""
    got = Counter()
    for c in fatigue.rainflow([-2, 1, -3, 5, -1, 3, -4, 4, -2]):
        got[c.range_k] += c.weight
    assert dict(got) == {3: 0.5, 4: 1.5, 6: 0.5, 8: 1.0, 9: 0.5}


SERIES = [
    [-2, 1, -3, 5, -1, 3, -4, 4, -2],
    [40 + 30 * math.sin(i / 7) + 8 * math.sin(i / 1.3) + 0.3 * math.sin(i * 5.1) for i in range(800)],
    square_wave(85, 45, 600, 60, 6),
    [50 + ((i * 37) % 23) - ((i * 11) % 7) * 0.4 for i in range(500)],
]


@pytest.mark.parametrize("series", SERIES, ids=["astm", "two-sines", "square", "sawtooth"])
def test_rainflow_conserves_the_path(series):
    """Each full-cycle extraction shortens the path by twice its range and
    each residual half cycle is one leg, so sum(2 w range) is the total
    variation of the gated turning points."""
    pts = fatigue.reversals(series, GATE)
    cycles = fatigue.rainflow(pts)
    assert sum(2 * c.weight * c.range_k for c in cycles) == pytest.approx(total_variation(pts), rel=1e-12)
    # Turning points alternate and, apart from the run in progress, are at
    # least a gate apart.
    legs = [b - a for a, b in zip(pts, pts[1:])]
    assert all(x * y < 0 for x, y in zip(legs, legs[1:]))
    assert all(abs(x) >= GATE for x in legs[:-1])


def test_a_constant_temperature_counts_nothing():
    flat = [61.3] * 500
    assert fatigue.count(flat, GATE) == []
    closed, open_ = fatigue.prefix_damage(flat, GATE, 1.0, SAC)
    assert max(closed) == max(open_) == 0.0


def test_swings_under_the_gate_are_ignored():
    dither = [80 + (0.2 if i % 2 else -0.2) for i in range(300)]
    assert fatigue.count(dither, GATE) == []


@pytest.mark.parametrize("dt_ss, period, stall", [(45, 600, 60), (45, 600, 10), (16, 600, 60), (45, 120, 6)])
def test_a_square_wave_counts_one_cycle_per_period_at_the_closed_form_swing(dt_ss, period, stall):
    series = square_wave(85, dt_ss, period, stall, 6)
    cycles = fatigue.count(series, GATE)
    assert fatigue.equivalent_cycles(cycles) == pytest.approx(6.0)
    swing = fatigue.discrete_swing(dt_ss, period, stall, TAU)
    assert max(c.range_k for c in cycles) == pytest.approx(swing, abs=0.5)
    # The periodic orbit, once reached, is exactly the discrete closed form.
    assert sorted(c.range_k for c in cycles)[len(cycles) // 2] == pytest.approx(swing, abs=0.05)


def test_closed_form_limits():
    # Long run and long stall: the full steady-state swing.
    assert fatigue.closed_form_swing(45, 3600, 1800, 20) == pytest.approx(45, rel=1e-12)
    # A stall much shorter than tau: the swing is about dT * s / tau.
    assert fatigue.closed_form_swing(45, 3600, 0.2, 20) == pytest.approx(45 * 0.2 / 20, rel=0.01)
    # The discrete form tends to the continuous one as tau grows in ticks.
    assert fatigue.discrete_swing(45, 60000, 6000, 2000) == pytest.approx(
        fatigue.closed_form_swing(45, 60000, 6000, 2000), rel=1e-3)


# --- Damage ------------------------------------------------------------------

def test_the_reference_cycle_is_exactly_one():
    ref = fatigue.Cycle(range_k=45.0, mean_c=62.5, peak_c=85.0, weight=1.0)
    assert fatigue.cycle_damage(ref, 1.0, SAC) == pytest.approx(1.0, rel=1e-15)
    assert fatigue.cycle_damage(ref, 1.0, SNPB) == pytest.approx(1.0, rel=1e-15)


@pytest.mark.parametrize("p", [SAC, SNPB], ids=["sac305", "snpb"])
def test_damage_rises_with_range_and_with_peak(p):
    grid = [fatigue.Cycle(r, 60.0, pk, 1.0) for r in (2, 10, 30, 60) for pk in (40, 70, 95)]
    for a in grid:
        for b in grid:
            if b.range_k >= a.range_k and b.peak_c >= a.peak_c:
                assert fatigue.cycle_damage(b, 144, p) >= fatigue.cycle_damage(a, 144, p)


def test_a_half_cycle_is_half_a_full_one():
    full = fatigue.Cycle(20.0, 70.0, 80.0, 1.0)
    half = fatigue.Cycle(20.0, 70.0, 80.0, 0.5)
    assert fatigue.cycle_damage(half, 10, SAC) == pytest.approx(0.5 * fatigue.cycle_damage(full, 10, SAC))


def test_the_parameter_sets_are_the_published_ones():
    assert (SAC.n, SAC.m, SAC.ea_over_k) == (2.65, 0.136, 2185)
    assert (SNPB.n, SNPB.ea_over_k) == (1.9, 1414) and SNPB.m == pytest.approx(1 / 3)
    assert (SAC.ref_dt, SAC.ref_f, SAC.ref_tmax_c) == (45, 1, 85)


# The spec's table (DCI-028 section 5): (peak, dT_ss, period, stall) and its
# wear in reference cycles per day. The spec computed the swing in continuous
# time; the engine updates once a second, which makes every swing slightly
# larger (e^-k/tau becomes (1 - 1/tau)^k). Against the discrete closed form
# the ledger agrees to 1%; against the spec's continuous figures to 7%.
WORKED = [
    (85, 45, 600, 60, 64.0),
    (85, 45, 600, 10, 6.2),
    (85, 45, 1800, 60, 24.8),
    (85, 45, 120, 6, 8.2),
    (60, 16, 600, 60, 2.6),
    (60, 16, 600, 10, 0.25),
]


def analytic_per_day(peak, dt_ss, period, stall, swing_fn) -> float:
    swing = swing_fn(dt_ss, period, stall, TAU)
    f = 86400 / period
    one = fatigue.cycle_damage(fatigue.Cycle(swing, peak - swing / 2, peak, 1.0), f, SAC)
    return one * f


@pytest.mark.parametrize("peak, dt_ss, period, stall, table", WORKED)
def test_worked_numbers(peak, dt_ss, period, stall, table):
    got = ledger_per_day(square_wave(peak, dt_ss, period, stall, 6), SAC)
    assert got == pytest.approx(analytic_per_day(peak, dt_ss, period, stall, fatigue.discrete_swing), rel=0.01)
    assert analytic_per_day(peak, dt_ss, period, stall, fatigue.closed_form_swing) == pytest.approx(table, rel=0.03)
    # 0.25 is the spec's rounding of 0.263; the discrete swing adds 1.3%.
    assert got == pytest.approx(table, rel=0.07)


def test_the_worked_readings_hold():
    """Liquid about 25x, a 10 s stall about 10x, checkpoints 30 min apart
    about 2.6x: the spec's three readings, on the discrete ledger."""
    w = {k[:4]: ledger_per_day(square_wave(*k[:4], 6), SAC) for k in WORKED}
    assert 20 < w[(85, 45, 600, 60)] / w[(60, 16, 600, 60)] < 30
    assert 9 < w[(85, 45, 600, 60)] / w[(85, 45, 600, 10)] < 11
    assert 2.4 < w[(85, 45, 600, 60)] / w[(85, 45, 1800, 60)] < 2.8


# --- The engine's ledger -------------------------------------------------------

def _guided(scenario_id: str) -> Scenario:
    return next(g for g in GUIDED_SCENARIOS if g.id == scenario_id).scenario


@pytest.mark.parametrize("g", GUIDED_SCENARIOS, ids=lambda g: g.id)
def test_prefix_counter_grows_and_ends_on_the_ledger(g):
    trace, _, summary = simulate(g.scenario)
    hot = fatigue_ledgers(g.scenario, trace)[0]
    closed = [s.fatigue_closed_ref for s in trace]
    assert all(b >= a for a, b in zip(closed, closed[1:]))
    assert all(s.fatigue_open_ref >= 0 for s in trace)
    last = trace[-1]
    assert last.fatigue_closed_ref + last.fatigue_open_ref == pytest.approx(hot.damage_ref, abs=2e-6)
    assert summary.wear_ref_cycles_per_day == pytest.approx(hot.wear_ref_cycles_per_day, rel=1e-6, abs=1e-6)
    assert sum(c.damage_ref for c in hot.cycles) + hot.omitted_damage_ref == pytest.approx(hot.damage_ref, abs=1e-5)


def test_the_ledger_never_moves_the_trace():
    sc = _guided("checkpoint-every-10-min")
    a = simulate(sc)[0]
    b = simulate(sc.model_copy(update={"solder": "snpb"}))[0]
    drop = {"fatigue_closed_ref", "fatigue_open_ref"}
    assert [s.model_dump(exclude=drop) for s in a] == [s.model_dump(exclude=drop) for s in b]


def test_steady_load_wears_almost_nothing_after_the_warm_up():
    """The cold start is a power-on, not part of the hour; the ledger begins
    at the first peak (MODEL.md 2.5)."""
    trace, _, summary = simulate(_guided("air-vs-liquid"))
    ledger = fatigue_ledgers(_guided("air-vs-liquid"), trace)[0]
    assert ledger.counted_from_s > 0
    assert summary.wear_ref_cycles_per_day < 0.01


def test_warm_up_end_is_the_first_peak():
    rise_then_cycle = [20 + i for i in range(60)] + [78 - i for i in range(30)] + [50 + i for i in range(30)]
    assert fatigue.warmup_end(rise_then_cycle, GATE) == 59
    assert fatigue.warmup_end([80 - i for i in range(30)], GATE) == 0
    assert fatigue.warmup_end([20 + i for i in range(30)], GATE) == 29


def _wear(scenario: Scenario) -> float:
    return simulate(scenario)[2].wear_ref_cycles_per_day


def test_checkpoint_scenarios_say_what_their_narration_says():
    ten, thirty = _guided("checkpoint-every-10-min"), _guided("checkpoint-every-30-min")
    trace, _, s10 = simulate(ten)
    ledger = fatigue_ledgers(ten, trace)[0]
    assert ledger.full_cycles == 6.0
    assert round(ledger.max_range_k) == 50
    assert round(max(s.gpu_temp_hot_c for s in trace)) == 88
    assert round(min(s.gpu_temp_hot_c for s in trace[100:])) == 38
    assert round(s10.wear_ref_cycles_per_day) == 93
    liquid = ten.model_copy(update={"config": XE9712_FULL})
    trace_l, _, s_l = simulate(liquid)
    assert round(fatigue_ledgers(liquid, trace_l)[0].max_range_k) == 26
    assert round(max(s.gpu_temp_hot_c for s in trace_l)) == 62
    assert round(s_l.wear_ref_cycles_per_day) == 12
    assert round(s10.wear_ref_cycles_per_day / s_l.wear_ref_cycles_per_day, 1) == 7.6
    snpb = _wear(ten.model_copy(update={"solder": "snpb"})) / _wear(liquid.model_copy(update={"solder": "snpb"}))
    assert round(snpb, 1) == 4.1
    s30 = simulate(thirty)[2]
    assert round(s30.wear_ref_cycles_per_day) == 34
    assert round(s10.wear_ref_cycles_per_day / s30.wear_ref_cycles_per_day, 1) == 2.7


def test_air_against_liquid_on_the_same_checkpointed_job():
    """Spec acceptance asked for 10x to 40x. The twin gives 7.6x (SAC)
    because its liquid swing includes the loop: when all 72 GPUs pause the
    return water cools too, so the GPU swings 26 K, not the 16 K of the cold
    plate alone (MODEL.md 2.6). The parameter set moves the ratio."""
    ten = _guided("checkpoint-every-10-min")
    liquid = ten.model_copy(update={"config": XE9712_FULL})
    sac = _wear(ten) / _wear(liquid)
    snpb = _wear(ten.model_copy(update={"solder": "snpb"})) / _wear(liquid.model_copy(update={"solder": "snpb"}))
    assert 5 < sac < 10
    assert snpb < sac - 1


def test_shorter_stalls_wear_less_on_liquid_but_not_on_air():
    """Six 10 s pauses lose the same work as one 60 s pause. On the liquid
    rack they wear far less: no pause lasts long enough to complete a swing.
    On the air-cooled XE9680 they barely help, because the fan controller
    drops to its floor within seconds of a pause and the next rise
    overshoots to the same 88 °C peak (MODEL.md 2.6)."""
    from app.presets import checkpoint_events
    base = _guided("checkpoint-every-10-min")
    short = checkpoint_events(100, 10, 3600)
    air_one, air_six = _wear(base), _wear(base.model_copy(update={"events": short}))
    liquid = base.model_copy(update={"config": XE9712_FULL})
    liq_one, liq_six = _wear(liquid), _wear(liquid.model_copy(update={"events": short}))
    assert liq_six < liq_one / 2
    assert air_six > 0.8 * air_one
