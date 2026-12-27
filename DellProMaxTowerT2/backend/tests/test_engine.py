"""Full-trace invariants for the Pro Max Tower T2 power-budget engine: assert
over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    AUX_LIMIT_W,
    CERTIFIED_POINTS,
    CPUS,
    FITTED_CPU,
    FITTED_GPU,
    FITTED_PSU,
    GPUS,
    MATRIX_BUILDS,
    PSUS,
    REST_ALLOWANCE_W,
    SLOT_LIMIT_W,
    efficiency,
    efficiency_curve,
    fit,
    fit_matrix,
    ledger,
    peak_dc,
    simulate,
)
from app.models import BudgetState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "power", "post", "boot", "idle", "prepare", "ramp", "peak",
    "sustained", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
PSU = PSUS[FITTED_PSU]
CPU = CPUS[FITTED_CPU]
GPU = GPUS[FITTED_GPU]


def _at(phase: str) -> BudgetState:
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


# --- the hero counter -------------------------------------------------------

def test_over_budget_is_zero_on_every_step():
    """The hero counter. No step — not the CPU burst, not the ramp, not the
    step where both peak together, not the hours after — asks the fitted
    supply for more than its rating."""
    for s in simulate():
        assert s.over_budget_watts == 0, f"step {s.step} ({s.phase})"
        assert s.dc_watts <= s.psu_rating_watts


def test_the_model_refuses_an_over_budget_state():
    """Zero is a constraint of the wire model as well as a test: a state
    carrying a positive overBudgetWatts cannot be constructed."""
    good = simulate()[0].model_dump()
    with pytest.raises(ValidationError):
        BudgetState(**{**good, "over_budget_watts": 1})


def test_the_counter_is_computed_not_typed():
    """overBudgetWatts is max(0, DC - rating). The same ledger returns a
    positive number for a supply that is too small, so the zero in the trace
    is a result, not a constant."""
    peak = _at("peak")
    small = PSUS["psu-360"].rating_w
    row = ledger(peak.cpu_watts, peak.gpu_watts, peak.rest_watts, small)
    assert row["over_budget_watts"] == peak.dc_watts - small > 0
    assert row["headroom_watts"] < 0


# --- the ledger closes ------------------------------------------------------

def test_dc_is_the_sum_of_its_three_terms_on_every_step():
    for s in simulate():
        assert s.dc_watts == s.cpu_watts + s.gpu_watts + s.rest_watts, s.step


def test_headroom_is_rating_minus_dc_on_every_step():
    for s in simulate():
        assert s.headroom_watts == s.psu_rating_watts - s.dc_watts, s.step
        assert s.headroom_watts >= 0


def test_wall_is_dc_over_efficiency_on_every_step():
    """wall = DC / efficiency, to the watt; the difference is the supply's
    own heat and is never negative."""
    for s in simulate():
        if s.dc_watts == 0:
            assert s.wall_watts == 0 and s.loss_watts == 0
            continue
        eta = efficiency(s.dc_watts / s.psu_rating_watts)
        assert abs(s.wall_watts - s.dc_watts / eta) <= 0.5, s.step
        assert s.loss_watts == s.wall_watts - s.dc_watts > 0, s.step
        assert s.efficiency_percent == round(eta * 100, 1)


def test_load_percent_is_dc_over_rating():
    for s in simulate():
        assert s.load_percent == round(100 * s.dc_watts / s.psu_rating_watts)


def test_the_rating_never_changes():
    """The supply was chosen at purchase; nothing in the trace changes it."""
    assert {s.psu_rating_watts for s in simulate()} == {PSU.rating_w}


# --- the parts stay inside their published limits ---------------------------

def test_no_part_exceeds_its_published_limit():
    for s in simulate():
        assert 0 <= s.cpu_watts <= CPU.turbo_w, s.step
        assert 0 <= s.gpu_watts <= GPU.board_w, s.step
        assert 0 <= s.rest_watts <= REST_ALLOWANCE_W, s.step


def test_the_peak_step_is_the_worst_case_the_sizing_assumes():
    """At the peak both big parts are at their limits at once, and the trace's
    DC load equals the figure the fit arithmetic uses."""
    peak = _at("peak")
    assert peak.cpu_watts == CPU.turbo_w
    assert peak.gpu_watts == GPU.board_w
    assert peak.rest_watts == REST_ALLOWANCE_W
    assert peak.dc_watts == peak_dc(CPU.turbo_w, GPU.board_w)


def test_headroom_is_smallest_at_the_peak_and_while_it_is_held():
    trace = simulate()
    low = min(s.headroom_watts for s in trace)
    assert [s.phase for s in trace if s.headroom_watts == low] == ["peak", "sustained"]
    assert low == PSU.rating_w - peak_dc(CPU.turbo_w, GPU.board_w) > 0


def test_the_cpu_bursts_before_the_gpu_ramps():
    """The job starts on the processor: at prepare the CPU is at its turbo
    limit while the card is still nearly idle."""
    prepare = _at("prepare")
    assert prepare.cpu_watts == CPU.turbo_w
    assert prepare.gpu_watts < GPU.board_w / 4
    assert _at("ramp").gpu_watts > prepare.gpu_watts
    assert _at("ramp").gpu_watts < GPU.board_w


def test_dc_rises_monotonically_from_idle_to_the_peak():
    order = ["idle", "prepare", "ramp", "peak"]
    loads = [_at(p).dc_watts for p in order]
    assert loads == sorted(loads) and len(set(loads)) == len(loads)


def test_the_peak_is_the_continuous_load():
    """Dell states unlimited turbo duration at 250 W for this tower, so the
    twin assumes no fall back to base power: hours later the ledger is the
    peak's ledger, term for term. The supply carries the sum of maxima
    continuously, which is what a rating describes."""
    peak, held = _at("peak"), _at("sustained")
    assert (held.cpu_watts, held.gpu_watts, held.rest_watts) == (
        peak.cpu_watts, peak.gpu_watts, peak.rest_watts,
    )
    assert held.cpu_watts == CPU.turbo_w > CPU.base_w
    assert held.elapsed_seconds - peak.elapsed_seconds >= 3600


def test_the_job_ends_back_at_idle_draw():
    assert _at("done").dc_watts == _at("idle").dc_watts


# --- the long stage ---------------------------------------------------------

def test_the_sustained_render_is_the_unique_longest_stage():
    """A rating is a continuous figure: the stage that tests it is hours
    long, and it is the one the playback dwells on."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    top = max(costs)
    assert costs.count(top) == 1
    assert trace[costs.index(top)].phase == "sustained"
    spans = [b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])]
    assert max(spans) == spans[costs.index(top) - 1]


# --- what is lit ------------------------------------------------------------

def test_the_supply_and_rail_are_lit_whenever_anything_draws_power():
    for s in simulate():
        if s.dc_watts > 0:
            assert {"supply", "rail", "wall"} <= _kinds(s), s.step
        else:
            assert s.active_regions == []


def test_the_cable_is_lit_exactly_when_the_card_draws_more_than_the_slot_gives():
    """The slot can deliver 75 W. Above that the auxiliary cable carries the
    difference, so it is lit on exactly those steps."""
    for s in simulate():
        assert ("aux" in _kinds(s)) == (s.gpu_watts > SLOT_LIMIT_W), s.step


def test_the_cooler_runs_whenever_the_cpu_is_above_base_power():
    for s in simulate():
        if s.cpu_watts > CPU.base_w:
            assert "cooling" in _kinds(s), s.step


# --- the efficiency curve ---------------------------------------------------

def test_efficiency_passes_through_the_certified_points():
    """The 20%, 50% and 100% points are the 80 Plus Platinum minimums at
    115 V; everything between is interpolation, everything below 20% is an
    illustrative estimate."""
    for load, eta in CERTIFIED_POINTS:
        assert efficiency(load) == pytest.approx(eta)
    assert efficiency(0.5) == max(efficiency(x / 100) for x in range(1, 101))


def test_efficiency_is_bounded_and_poor_at_very_light_load():
    for x in range(0, 121):
        assert 0.5 < efficiency(x / 100) < 1.0
    assert efficiency(0.05) < efficiency(0.20)


def test_a_big_supply_idles_in_the_poor_part_of_its_curve():
    """The honest cost of headroom: at idle the fitted supply is far below
    20% load, where its efficiency is lowest in the whole trace's running
    steps."""
    idle = _at("idle")
    assert idle.load_percent < 20
    assert idle.efficiency_percent < _at("peak").efficiency_percent


# --- the same sum, other builds ---------------------------------------------

def test_fit_is_a_sum_compared_with_a_rating():
    for row in fit_matrix():
        assert row.peak_dc_watts == row.cpu_peak_watts + row.gpu_peak_watts + row.rest_watts
        assert row.rest_watts == REST_ALLOWANCE_W
        assert row.headroom_watts == row.psu_rating_watts - row.peak_dc_watts
        assert row.over_budget_watts == max(0, row.peak_dc_watts - row.psu_rating_watts)
        assert row.fits == (row.peak_dc_watts <= row.psu_rating_watts)


def test_the_matrix_uses_published_part_figures():
    for row in fit_matrix():
        assert row.psu_rating_watts == PSUS[row.psu_id].rating_w
        assert row.cpu_peak_watts == CPUS[row.cpu_id].turbo_w
        assert row.gpu_peak_watts == GPUS[row.gpu_id].board_w


def test_the_small_supply_cannot_take_the_big_card_by_arithmetic():
    """The claim the twin exists for, computed: with the smallest supply the
    big card alone is more than the whole rating, before the processor or
    anything else is counted."""
    small = PSUS["psu-360"]
    assert GPU.board_w > small.rating_w
    for cpu_id in CPUS:
        row = fit("psu-360", cpu_id, FITTED_GPU)
        assert not row.fits and row.over_budget_watts > 0


def test_every_supply_fits_something_and_only_the_largest_fits_the_big_card():
    by_psu: dict[str, list] = {}
    for row in fit_matrix():
        by_psu.setdefault(row.psu_id, []).append(row)
    assert set(by_psu) == set(PSUS)
    for psu_id, rows in by_psu.items():
        assert any(r.fits for r in rows), psu_id
    largest = max(PSUS.values(), key=lambda p: p.rating_w).id
    for row in fit_matrix():
        if row.gpu_id == FITTED_GPU and row.fits:
            assert row.psu_id == largest


def test_the_matrix_shows_both_outcomes_and_marks_the_fitted_build():
    rows = fit_matrix()
    assert any(r.fits for r in rows) and any(not r.fits for r in rows)
    fitted = [r for r in rows if r.fitted]
    assert len(fitted) == 1
    (row,) = fitted
    assert (row.psu_id, row.cpu_id, row.gpu_id) == (FITTED_PSU, FITTED_CPU, FITTED_GPU)
    assert row.fits
    assert row.headroom_watts == _at("peak").headroom_watts


def test_each_row_is_three_bars_that_sum_to_its_peak():
    """DCI-271: the page stacks these three segments on one watt axis."""
    rows = fit_matrix()
    for r in rows:
        assert r.cpu_peak_watts + r.gpu_peak_watts + r.rest_watts == r.peak_dc_watts
        assert r.over_budget_watts == max(0, r.peak_dc_watts - r.psu_rating_watts)
    assert [r.over_budget_watts for r in rows if not r.fits] == [57, 580, 40, 190]
    assert [r.headroom_watts for r in rows if r.fits] == [99, 18, 28, 110, 560]


def test_the_served_curve_is_the_one_the_trace_uses():
    curve = efficiency_curve()
    certified = [p for p in curve if not p.estimated]
    assert [(p.load_percent, p.efficiency_percent) for p in certified] == [
        (round(x * 100, 2), round(y * 100, 2)) for x, y in CERTIFIED_POINTS
    ]
    assert all(p.load_percent < 20 for p in curve if p.estimated)
    for p in curve:
        assert efficiency(p.load_percent / 100) == pytest.approx(p.efficiency_percent / 100)
    # Every step with a load sits on those straight lines.
    for s in simulate():
        if s.dc_watts == 0:
            continue
        x = s.dc_watts / s.psu_rating_watts * 100
        a, b = next((a, b) for a, b in zip(curve, curve[1:]) if x <= b.load_percent)
        t = (x - a.load_percent) / (b.load_percent - a.load_percent)
        y = a.efficiency_percent + t * (b.efficiency_percent - a.efficiency_percent)
        assert s.efficiency_percent == pytest.approx(y, abs=0.06)
    assert [_at(p).efficiency_percent for p in ("power", "idle", "peak")] == [74.3, 78.9, 91.2]


def test_matrix_builds_reference_real_parts():
    for psu_id, cpu_id, gpu_id in MATRIX_BUILDS:
        assert psu_id in PSUS and cpu_id in CPUS and gpu_id in GPUS


def test_a_bigger_supply_never_fits_less():
    """Monotone in the rating: any build that fits a supply fits every
    larger one."""
    ratings = sorted(PSUS.values(), key=lambda p: p.rating_w)
    for cpu_id in CPUS:
        for gpu_id in GPUS:
            seen_fit = False
            for psu in ratings:
                ok = fit(psu.id, cpu_id, gpu_id).fits
                assert ok or not seen_fit
                seen_fit = seen_fit or ok


def test_connector_limits_are_the_standard_ones():
    assert (SLOT_LIMIT_W, AUX_LIMIT_W) == (75, 600)
    for gpu in GPUS.values():
        assert gpu.board_w <= SLOT_LIMIT_W + AUX_LIMIT_W, gpu.id
