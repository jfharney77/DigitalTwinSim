"""The closed forms in app/cell.py: the catalog item's pinned values, and
each formula checked against a second route to the same number (a
step-by-step integration, or the formula inverted).

The spec's figures (DCI-367) are quoted beside each pin. Where the exact
arithmetic differs from the spec's rounding, the test pins the arithmetic
and says so.
"""

from __future__ import annotations

import ast
import math
import pathlib

import pytest

from app import cell

C = cell.keyboard_cell_f()
R = cell.leak_resistance_ohm()
LOAD = cell.average_load_w()
DAY = cell.SECONDS_PER_DAY


def test_the_module_is_pure():
    """Only math, dataclasses and typing: no IO, clock, randomness or web."""
    source = pathlib.Path(cell.__file__).read_text()
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "math", "dataclasses", "typing"}, imported


# --- the spec's pinned values ------------------------------------------------


def test_the_average_draw_is_63_9_microwatts():
    """0.6 mW for a quarter of an 8-hour day, five days a week; 30 µW asleep."""
    assert cell.typing_share() == pytest.approx(0.25 * 8 / 24 * 5 / 7)
    assert LOAD * 1e6 == pytest.approx(63.93, abs=0.005)


def test_three_months_implies_about_223_farads_and_700_joules():
    """Spec: about 223 F, usable about 700 J (0.195 Wh)."""
    assert C == pytest.approx(222.67, abs=0.01)
    assert round(C) == 223
    assert cell.usable_j(C) == pytest.approx(700.31, abs=0.01)
    assert cell.usable_j(C) / 3600 == pytest.approx(0.1945, abs=0.0001)
    assert cell.runtime_days(C, LOAD, cell.BOOST_ETA, R) == pytest.approx(90.0, abs=1e-9)


def test_without_leakage_the_same_cell_runs_108_days():
    """Spec: 108 days, so leakage costs about 18 days, a sixth of the run."""
    no_leak = cell.runtime_days(C, LOAD, cell.BOOST_ETA, None)
    assert no_leak == pytest.approx(107.77, abs=0.01)
    cost = no_leak - 90.0
    assert cost == pytest.approx(17.77, abs=0.01)
    # A sixth of the no-leak run (0.165), which is a fifth of the 90 days.
    assert cost / no_leak == pytest.approx(1 / 6, abs=0.005)
    assert cost / 90.0 == pytest.approx(0.197, abs=0.001)


@pytest.mark.parametrize("amps, joules, days_at_average", [
    (1.0, 5.06, 0.65),
    (2.0, 10.22, 1.31),
    (3.0, 15.51, 1.99),
])
def test_five_seconds_from_the_cutoff_at_constant_current(amps, joules, days_at_average):
    """Spec: 5.1 J at 1 A (0.65 day), 10.2 J at 2 A (1.31 days), 15.5 J at
    3 A (2.0 days), a day being the run's average 7.8 J."""
    added = cell.turbo_j(C, cell.V_CUT, amps)
    assert added == pytest.approx(joules, abs=0.005)
    day_j = cell.usable_j(C) / 90.0
    assert day_j == pytest.approx(7.78, abs=0.005)
    assert added / day_j == pytest.approx(days_at_average, abs=0.005)


def test_a_full_day_in_five_seconds_needs_about_one_and_a_half_amps_into_the_cell():
    amps = cell.current_for_turbo_a(C, cell.usable_j(C) / 90.0)
    assert amps == pytest.approx(1.53, abs=0.005)
    assert cell.turbo_j(C, cell.V_CUT, amps) == pytest.approx(cell.usable_j(C) / 90.0)


def test_from_empty_the_first_111_seconds_at_2_amps_only_reach_the_cutoff():
    """Spec: about 112 s. C x 1.0 V / 2 A with C = 222.67 F is 111.3 s; the
    spec's 112 comes from rounding C up to 223 first."""
    assert cell.time_to_cutoff_s(C, 0.0, cell.V_CUT, 2.0) == pytest.approx(111.34, abs=0.01)
    assert cell.turbo_j(C, 0.0, 2.0) == 0.0
    assert cell.turbo_j(C, 0.05, 2.0) == 0.0


def test_a_full_charge_at_2_amps_takes_3_2_minutes_from_the_cutoff_and_5_0_from_empty():
    assert cell.time_to_full_s(C, cell.V_CUT, 2.0) / 60 == pytest.approx(3.15, abs=0.005)
    assert cell.time_to_full_s(C, 0.0, 2.0) / 60 == pytest.approx(5.01, abs=0.005)


def test_the_band_below_the_cutoff_is_14_percent_of_the_energy_and_37_percent_of_the_time():
    assert cell.stranded_j(C, cell.V_MAX) / cell.stored_j(C, cell.V_MAX) == pytest.approx(0.137, abs=0.001)
    share = cell.time_to_cutoff_s(C, 0.0, cell.V_CUT, 2.0) / cell.time_to_full_s(C, 0.0, 2.0)
    assert share == pytest.approx(0.370, abs=0.001)


def test_the_leak_time_constant_is_696_days():
    """Spec: about 698 days and 4.4 years from 1.0 V to 0.1 V. R C with the
    unrounded C is 695.9 days; the 4.4 years stands."""
    tau_days = R * C / DAY
    assert tau_days == pytest.approx(695.9, abs=0.1)
    assert tau_days * math.log(10) / 365 == pytest.approx(4.39, abs=0.005)
    v = cell.voltage_after(C, 1.0, tau_days * math.log(10) * DAY, 0.0, r_leak=R)
    assert v == pytest.approx(0.1, abs=1e-9)


# --- Dell's charging current, read two ways ---------------------------------


def test_dells_820_milliamps_read_as_cell_current_falls_short_of_a_day():
    added = cell.turbo_j(C, cell.V_CUT, cell.KEYBOARD_CHARGE_A_MAX)
    assert added == pytest.approx(4.14, abs=0.005)
    assert added < cell.usable_j(C) / 90.0


def test_dells_820_milliamps_read_as_port_current_covers_two_days():
    p = cell.charger_cell_w()
    assert p == pytest.approx(5.0 * 0.82 * 0.85)
    limit = cell.charger_current_limit_a(p)
    v1 = cell.charge(C, cell.V_CUT, 5.0, p, limit)
    added = cell.usable_added_j(C, cell.V_CUT, v1)
    assert added == pytest.approx(17.425, abs=0.001)
    assert added == pytest.approx(p * 5.0)
    assert added / (cell.usable_j(C) / 90.0) == pytest.approx(2.24, abs=0.005)


def test_on_the_traces_charger_five_seconds_from_0_05_volts_add_nothing_usable():
    """The acceptance criterion's second half."""
    p = cell.charger_cell_w()
    limit = cell.charger_current_limit_a(p)
    v1 = cell.charge(C, 0.05, 5.0, p, limit)
    assert v1 < cell.V_CUT
    assert cell.usable_added_j(C, 0.05, v1) == 0.0
    assert cell.charge_time_s(C, 0.05, cell.V_CUT, p, limit) > 5.0


# --- each formula against a second route ------------------------------------


def _integrate(c_f, v0, seconds, load_w, r_leak, steps=200_000):
    """Midpoint integration of C V dV/dt = -P - V^2/R: returns the final
    voltage and the joules leaked. Shares nothing with the closed forms."""
    p = load_w / cell.BOOST_ETA
    dt = seconds / steps
    u = v0 * v0
    leaked = 0.0
    for _ in range(steps):
        k1 = -(2.0 / c_f) * (p + (u / r_leak if r_leak else 0.0))
        um = u + 0.5 * dt * k1
        k2 = -(2.0 / c_f) * (p + (um / r_leak if r_leak else 0.0))
        if r_leak:
            leaked += um / r_leak * dt
        u += dt * k2
    return math.sqrt(u), leaked


@pytest.mark.parametrize("days", [1.0, 30.0, 90.0])
def test_voltage_and_leak_match_a_step_by_step_integration(days):
    v, leaked = _integrate(C, cell.V_MAX, days * DAY, LOAD, R)
    assert cell.voltage_after(C, cell.V_MAX, days * DAY, LOAD, r_leak=R) == pytest.approx(v, abs=1e-6)
    assert cell.leaked_j(C, cell.V_MAX, days * DAY, LOAD, r_leak=R) == pytest.approx(leaked, rel=1e-6)


def test_the_run_time_is_where_the_integrated_voltage_meets_the_cutoff():
    t = cell.runtime_s(C, LOAD, cell.BOOST_ETA, R)
    v, _ = _integrate(C, cell.V_MAX, t, LOAD, R)
    assert v == pytest.approx(cell.V_CUT, abs=1e-6)


@pytest.mark.parametrize("load, r_leak, v0", [
    (LOAD, R, 2.7), (LOAD, None, 2.7), (2e-4, R, 2.0), (5e-5, R / 3, 1.5), (1e-3, None, 1.2),
])
def test_energy_is_conserved_over_any_run(load, r_leak, v0):
    """Stored energy lost == load at the cell + leaked, to the cut-off."""
    t = cell.runtime_s(C, load, cell.BOOST_ETA, r_leak, v0)
    lost = cell.stored_j(C, v0) - cell.stored_j(C, cell.V_CUT)
    spent = load / cell.BOOST_ETA * t + cell.leaked_j(C, v0, t, load, cell.BOOST_ETA, r_leak)
    assert spent == pytest.approx(lost, rel=1e-9)


@pytest.mark.parametrize("c_f", [10.0, 100.0, 222.67, 1000.0])
@pytest.mark.parametrize("load", [1e-5, 6.4e-5, 4e-4, 5e-3])
@pytest.mark.parametrize("r_leak", [5e4, 2.7e5, 5e6])
def test_leakage_always_shortens_the_run(c_f, load, r_leak):
    """The acceptance criterion: runtime with zero leakage exceeds runtime
    with leakage on every input."""
    assert cell.runtime_days(c_f, load, cell.BOOST_ETA, None) > cell.runtime_days(
        c_f, load, cell.BOOST_ETA, r_leak
    )


@pytest.mark.parametrize("days", [45.0, 60.0, 90.0])
def test_fit_and_load_invert_the_run_time(days):
    c_f = cell.fit_capacitance(days, 2.5e-4, cell.BOOST_ETA, R)
    assert cell.runtime_days(c_f, 2.5e-4, cell.BOOST_ETA, R) == pytest.approx(days)
    load = cell.load_for_runtime_w(C, days, cell.BOOST_ETA, R)
    assert cell.runtime_days(C, load, cell.BOOST_ETA, R) == pytest.approx(days)
    load0 = cell.load_for_runtime_w(C, days, cell.BOOST_ETA, None)
    assert cell.runtime_days(C, load0, cell.BOOST_ETA, None) == pytest.approx(days)


@pytest.mark.parametrize("v0", [0.0, 0.05, 0.6, 1.0, 1.8])
@pytest.mark.parametrize("seconds", [5.0, 20.0, 63.0, 150.0, 400.0])
def test_the_power_limited_charger_matches_a_step_by_step_integration(v0, seconds):
    p, limit = cell.charger_cell_w(), 3.0
    steps = 200_000
    dt = seconds / steps
    v = v0
    for _ in range(steps):
        i = min(limit, p / v) if v > 0 else limit
        v = min(cell.V_MAX, v + i * dt / C)
    assert cell.charge(C, v0, seconds, p, limit) == pytest.approx(v, abs=2e-4)


@pytest.mark.parametrize("v0, v1", [(0.0, 1.0), (0.3, 0.9), (0.59, 2.7), (1.0, 2.7), (1.2, 1.3)])
def test_charge_time_inverts_charge(v0, v1):
    p, limit = cell.charger_cell_w(), cell.charger_current_limit_a()
    t = cell.charge_time_s(C, v0, v1, p, limit)
    assert cell.charge(C, v0, t, p, limit) == pytest.approx(v1, abs=1e-9)
    assert cell.charge_time_s(C, v1, v0, p, limit) == 0.0


def test_the_charger_never_passes_full():
    p, limit = cell.charger_cell_w(), cell.charger_current_limit_a()
    assert cell.charge(C, 2.6, 10_000.0, p, limit) == cell.V_MAX
    assert cell.turbo_j(C, 2.69, 3.0, 60.0) == pytest.approx(
        cell.stored_j(C, cell.V_MAX) - cell.stored_j(C, 2.69)
    )


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        cell.runtime_s(0.0, LOAD)
    with pytest.raises(ValueError):
        cell.runtime_s(C, -1.0)
    with pytest.raises(ValueError):
        cell.runtime_s(C, LOAD, eta=0.0)
    with pytest.raises(ValueError):
        cell.charge(C, 1.0, 5.0, 0.0, 1.0)
    with pytest.raises(ValueError):
        cell.time_to_cutoff_s(C, 0.0, 1.0, 0.0)
    with pytest.raises(ValueError):
        cell.fit_capacitance(0.0, LOAD)
    with pytest.raises(ValueError):
        cell.average_load_w(share=1.5)


# --- whose numbers ------------------------------------------------------------


def test_every_constant_says_whose_it_is():
    ids = [c.id for c in cell.CONSTANTS]
    assert len(ids) == len(set(ids))
    for c in cell.CONSTANTS:
        assert c.reason.strip(), c.id
        if c.estimated:
            assert c.reason.startswith("The twin's estimate"), c.id
        else:
            assert "Dell US product page" in c.reason or "definition" in c.reason, c.id


def test_dells_figures_are_the_ones_on_the_page():
    by_id = {c.id: c for c in cell.CONSTANTS}
    dells = {k: v.value for k, v in by_id.items() if not v.estimated}
    assert dells == {
        "keyboard-days": 90.0, "mouse-days-copy": 45.0, "mouse-days-table": 60.0,
        "turbo-seconds": 5.0, "keyboard-charge-min": 0.70, "keyboard-charge-max": 0.82,
        "mouse-charge-min": 0.50, "mouse-charge-power": 11.0, "usb-volts": 5.0,
    }
    assert "definition" in by_id["usb-volts"].reason
    assert "tbd in P3" in by_id["mouse-charge-power"].reason


def test_no_cell_figure_is_presented_as_dells():
    for cid in ("v-max", "v-cut", "boost-eta", "active-w", "sleep-w", "typing-share",
                "leak-a", "charger-eta", "mouse-load-low", "mouse-load-high"):
        assert {c.id: c for c in cell.CONSTANTS}[cid].estimated, cid
