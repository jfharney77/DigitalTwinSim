"""Full-trace invariants for the KM746 cell engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The numbers on a state are computed by the closed forms in app/cell.py, so
every test here rebuilds the quantity it checks by another route: from the
cell voltage, from the step before, or from a formula of its own.
"""

from __future__ import annotations

import hashlib
import json
import math

import pytest

from app import cell
from app.anatomy import ANATOMY
from app.engine import (
    C_F,
    CHARGE_PATH,
    CHARGER_LIMIT_A,
    CHARGER_W,
    DRAWER_DAYS,
    LOAD_W,
    R_LEAK,
    USE_PATH,
    cell_figures,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "full", "typing", "cutoff", "turbo", "day", "drawer", "no-turbo", "recharge",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate()
BY_PHASE = {s.phase: s for s in TRACE}  # the last step of each phase
DAY = cell.SECONDS_PER_DAY


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the default trace, as a digest. Prose is left
    out so a copy edit does not move it; numbers are rounded to nine places
    so the digest does not depend on the last bit of a float."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        d.pop("label")
        rows.append({k: round(v, 9) if isinstance(v, float) else v for k, v in d.items()})
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "64ebbce3d50d0aa8e2900194e30556aa47ed9d037c8ec59744113bf44e0e00a1"


# --- the ledger ---------------------------------------------------------------


def test_every_joule_is_placed_on_every_step():
    """energy in == delivered + converter loss + leaked + usable + below the
    cut-off, with the stored side rebuilt from the cell voltage."""
    for s in TRACE:
        # The cell's side, rebuilt from the voltage (served to six places,
        # which is worth about a millijoule on this cell).
        stored = 0.5 * C_F * s.cell_v ** 2
        assert stored == pytest.approx(s.stored_j, abs=1e-3), s.step
        out = s.delivered_j + s.converter_loss_j + s.leaked_j + s.usable_j + s.below_cutoff_j
        assert out == pytest.approx(s.energy_in_j, abs=1e-5), s.step  # served to six places
        assert s.unaccounted_j == 0.0, s.step
        assert s.energy_in_j == pytest.approx(s.start_j + s.charged_j)


def test_stored_energy_splits_at_the_cutoff():
    for s in TRACE:
        assert s.stored_j == pytest.approx(0.5 * C_F * s.cell_v ** 2)
        assert s.below_cutoff_j == pytest.approx(0.5 * C_F * min(s.cell_v, cell.V_CUT) ** 2)
        assert s.usable_j + s.below_cutoff_j == pytest.approx(s.stored_j)
        if s.cell_v <= cell.V_CUT + 1e-9:
            assert s.usable_j == pytest.approx(0.0, abs=1e-9), s.step


def test_the_converter_loss_is_the_boost_efficiency_applied_to_what_was_delivered():
    for s in TRACE:
        assert s.converter_loss_j == pytest.approx(s.delivered_j * (1 / cell.BOOST_ETA - 1))


def test_the_ledger_only_grows():
    for a, b in zip(TRACE, TRACE[1:]):
        for field in ("charged_j", "delivered_j", "converter_loss_j", "leaked_j", "energy_in_j"):
            # energy_in_j is the sum of parts rounded to a microjoule.
            assert getattr(b, field) >= getattr(a, field) - 1e-5, (b.step, field)


def test_charging_steps_add_exactly_what_the_charger_delivered():
    for a, b in zip(TRACE, TRACE[1:]):
        if b.mode == "charging":
            assert b.step_added_j == pytest.approx(b.stored_j - a.stored_j)
            assert b.charged_j - a.charged_j == pytest.approx(b.step_added_j)
            assert b.step_added_j <= CHARGER_W * b.step_charge_s + 1e-9
            assert (b.delivered_j, b.leaked_j) == (a.delivered_j, a.leaked_j)
        else:
            assert (b.step_charge_s, b.step_added_j, b.step_usable_added_j) == (0.0, 0.0, 0.0)
            assert b.charged_j == a.charged_j
            assert b.cell_v <= a.cell_v


# --- the run ------------------------------------------------------------------


def test_the_run_ends_at_the_cutoff_on_day_90():
    cut = BY_PHASE["cutoff"]
    assert cut.day == pytest.approx(90.0)
    assert cut.cell_v == pytest.approx(cell.V_CUT, abs=1e-9)
    assert cut.usable_j == pytest.approx(0.0, abs=1e-6)
    assert not cut.powered and cut.mode == "off"
    assert cut.days_left == pytest.approx(0.0, abs=1e-6)


def test_the_voltage_falls_on_every_step_of_the_run():
    run = TRACE[:4]
    volts = [s.cell_v for s in run]
    assert volts == sorted(volts, reverse=True) and len(set(volts)) == 4
    assert [round(v, 2) for v in volts] == [2.7, 2.24, 1.71, 1.0]
    assert [round(s.days_left) for s in run] == [90, 60, 30, 0]


def test_the_cell_leaks_fastest_when_fullest():
    """More than a third of the usable energy goes in the first third of the
    run, and each month leaks less than the one before."""
    full, m1, m2, cut = TRACE[:4]
    assert (full.usable_j - m1.usable_j) / full.usable_j > 1 / 3
    months = [m1.leaked_j, m2.leaked_j - m1.leaked_j, cut.leaked_j - m2.leaked_j]
    assert months == sorted(months, reverse=True)
    assert [round(x) for x in (m1.leaked_j, m2.leaked_j, cut.leaked_j)] == [59, 97, 115]


def test_the_runs_ledger_at_the_cutoff():
    cut = BY_PHASE["cutoff"]
    assert cut.delivered_j == pytest.approx(LOAD_W * 90 * DAY)
    assert round(cut.delivered_j) == 497 and round(cut.converter_loss_j) == 88
    spent = cut.delivered_j + cut.converter_loss_j + cut.leaked_j
    assert spent == pytest.approx(cell_figures().usable_full_j)


def test_the_band_below_the_cutoff_is_never_spent_by_the_keyboard():
    """While the keyboard is in use the cell never goes below the cut-off;
    only storage takes it there."""
    for s in TRACE:
        if s.mode in ("in-use", "off"):
            assert s.cell_v >= cell.V_CUT - 1e-9, s.step
            assert s.below_cutoff_j == pytest.approx(cell_figures().below_cutoff_full_j)


# --- the two five-second charges ----------------------------------------------


def test_five_seconds_from_the_cutoff_add_more_than_a_days_energy():
    """The acceptance criterion's first half, at the trace's default charger."""
    before, turbo = BY_PHASE["cutoff"], BY_PHASE["turbo"]
    assert turbo.step_charge_s == cell.TURBO_SECONDS == 5.0
    assert before.cell_v == pytest.approx(cell.V_CUT)
    assert turbo.step_usable_added_j == pytest.approx(turbo.step_added_j)
    assert turbo.step_usable_added_j == pytest.approx(CHARGER_W * 5.0)
    assert turbo.step_usable_added_j == pytest.approx(17.425, abs=1e-3)
    assert turbo.step_usable_added_j > cell_figures().day_j
    assert turbo.days_left > 1.0 and turbo.powered


def test_the_day_after_the_turbo_charge_ends_with_energy_to_spare():
    turbo, day = BY_PHASE["turbo"], BY_PHASE["day"]
    assert day.day - turbo.day == pytest.approx(1.0, abs=1e-3)
    assert day.powered and day.usable_j > 0
    assert day.days_left == pytest.approx(turbo.days_left - 1.0, abs=1e-6)
    spent = turbo.usable_j - day.usable_j
    assert spent == pytest.approx(
        (day.delivered_j - turbo.delivered_j) / cell.BOOST_ETA + (day.leaked_j - turbo.leaked_j)
    )


def test_a_year_in_the_drawer_leaves_the_cell_below_the_cutoff():
    day, drawer = BY_PHASE["day"], BY_PHASE["drawer"]
    assert drawer.day - day.day == pytest.approx(DRAWER_DAYS)
    assert drawer.cell_v < cell.V_CUT and not drawer.powered and drawer.mode == "stored"
    assert drawer.usable_j == 0.0
    assert round(drawer.cell_v, 2) == 0.59
    # Rebuilt by its own route: asleep to the cut-off, then exp(-t / RC).
    asleep = cell.runtime_s(C_F, cell.SLEEP_W, cell.BOOST_ETA, R_LEAK, day.cell_v)
    want = cell.V_CUT * math.exp(-(DRAWER_DAYS * DAY - asleep) / (R_LEAK * C_F))
    assert drawer.cell_v == pytest.approx(want, abs=1e-6)
    assert asleep / DAY == pytest.approx(3.12, abs=0.01)


def test_five_seconds_from_below_the_cutoff_add_zero_usable_joules():
    drawer, nothing = BY_PHASE["drawer"], BY_PHASE["no-turbo"]
    assert nothing.step_charge_s == 5.0
    assert nothing.step_added_j > 10.0
    assert nothing.step_usable_added_j == 0.0
    assert nothing.usable_j == 0.0 and not nothing.powered
    assert drawer.cell_v < nothing.cell_v < cell.V_CUT
    assert nothing.seconds_to_cutoff == pytest.approx(drawer.seconds_to_cutoff - 5.0)
    assert round(drawer.seconds_to_cutoff) == 26 and round(nothing.seconds_to_cutoff) == 21


def test_the_same_charger_and_the_same_five_seconds_differ_only_in_where_the_cell_started():
    turbo, nothing = BY_PHASE["turbo"], BY_PHASE["no-turbo"]
    assert turbo.step_charge_s == nothing.step_charge_s
    assert turbo.step_usable_added_j > 0 == nothing.step_usable_added_j
    assert TRACE[turbo.step - 1].cell_v > TRACE[nothing.step - 1].cell_v


def test_seconds_to_cutoff_is_zero_whenever_the_cell_is_at_or_above_it():
    for s in TRACE:
        if s.cell_v >= cell.V_CUT - 1e-9:
            assert s.seconds_to_cutoff == pytest.approx(0.0, abs=1e-6), s.step
        else:
            assert s.seconds_to_cutoff == pytest.approx(
                C_F * (cell.V_CUT - s.cell_v) / CHARGER_LIMIT_A
            )


def test_the_full_charge_returns_the_cell_to_where_the_trace_began():
    first, last = TRACE[0], TRACE[-1]
    assert last.phase == "recharge"
    assert (last.cell_v, last.usable_j, last.days_left) == pytest.approx(
        (first.cell_v, first.usable_j, first.days_left)
    )
    nothing = BY_PHASE["no-turbo"]
    assert last.step_charge_s == pytest.approx(
        nothing.seconds_to_cutoff + cell_figures().usable_full_j / CHARGER_W
    )
    assert round(last.step_charge_s) == 222


# --- the drawing ----------------------------------------------------------------


def test_powered_means_above_the_cutoff_and_lights_the_electronics_only_in_use():
    for s in TRACE:
        assert s.powered == (s.cell_v > cell.V_CUT + 1e-9)
        lit = set(s.active_regions)
        if s.mode == "in-use" and s.phase != "full":
            assert set(USE_PATH) <= lit and "cell" in lit, s.step
        if not s.powered:
            assert not (set(USE_PATH) & lit), s.step
            assert "cell" not in lit, s.step


def test_the_charge_path_is_lit_exactly_on_charging_steps():
    for s in TRACE:
        on = set(CHARGE_PATH) <= set(s.active_regions)
        assert on == (s.mode == "charging"), s.step
        assert set(s.flow_regions) <= set(s.active_regions)


def test_the_usable_band_is_lit_only_when_it_holds_something():
    for s in TRACE:
        if "cell" in s.active_regions:
            assert s.usable_j > 0, s.step
    assert "cell" in BY_PHASE["turbo"].flow_regions
    assert "cell" not in BY_PHASE["no-turbo"].flow_regions
    assert "cell-floor" in BY_PHASE["no-turbo"].flow_regions


def test_the_longest_dwell_is_on_the_five_seconds_from_the_cutoff():
    longest = max(TRACE, key=lambda s: s.cycle_cost)
    assert longest.phase == "turbo"


def test_the_prose_quotes_the_runs_own_numbers():
    turbo, drawer, nothing = BY_PHASE["turbo"], BY_PHASE["drawer"], BY_PHASE["no-turbo"]
    assert "17.4 J" in turbo.description and "820 mA" in turbo.description
    assert "does not say where it is measured" in turbo.description
    assert f"{drawer.cell_v:.2f} V" in drawer.description
    assert "illustrative" in drawer.description
    assert "zero usable joules" in nothing.description
    assert "twin's estimates" in TRACE[0].description


def test_the_fitted_cell_is_the_one_the_claim_implies():
    fig = cell_figures()
    assert fig.capacitance_f == pytest.approx(cell.keyboard_cell_f())
    assert round(fig.capacitance_f) == 223 and round(fig.usable_full_j) == 700
    assert fig.charger_w == pytest.approx(5 * 0.82 * 0.85)
    assert fig.charger_limit_a == pytest.approx(fig.charger_w / cell.V_CUT)
    assert fig.day_j == pytest.approx(fig.usable_full_j / 90)
