"""DCI-313: the liquid-crystal director model, against its closed forms, the
spec's tables and an independent working (``tools/lc_response_tables.py``:
shooting for steady states, a sine series and Runge-Kutta for dynamics)."""

from __future__ import annotations

import ast
import importlib.util
import math
from dataclasses import replace
from pathlib import Path

import pytest

from twinkit import lcresponse as lc

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "lc_response_tables", ROOT / "tools" / "lc_response_tables.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

P = lc.BASELINE
F120, F48 = 1 / 120, 1 / 48


@pytest.fixture(scope="module")
def panel():
    return lc.Panel(P)


@pytest.fixture(scope="module")
def study():
    return tool.Study()


# --- closed forms -------------------------------------------------------------

def test_threshold_and_elastic_time_closed_forms():
    assert lc.threshold_v(P) == pytest.approx(1.975, abs=5e-4)
    assert lc.tau0_s(P) * 1e3 == pytest.approx(10.64, abs=5e-3)
    assert lc.max_stable_dt(P) == pytest.approx(9.11e-5, rel=1e-2)   # the spec said 1.2e-4


def _growth_rate(volts: float, layers: int = 48) -> float:
    """Log growth of a small first-mode tilt with no pretilt, 1/s."""
    flat = replace(P, pretilt_deg=0.0)
    th0 = [1e-4 * math.sin(math.pi * i / layers) for i in range(layers // 2 + 1)]
    th1, _ = lc.march(flat, th0, [(volts, 2e-3)], layers=layers, dt=2.5e-6)
    return math.log(th1[-1] / th0[-1]) / 2e-3


@pytest.mark.parametrize("ratio", [0.0, 0.9, 1.05, 1.1])
def test_first_mode_rate_matches_the_closed_form(ratio):
    volts = ratio * lc.threshold_v(P)
    assert _growth_rate(volts) == pytest.approx(lc.first_mode_rate(P, volts), rel=0.01)


def test_the_numerical_threshold_is_the_closed_form_within_one_percent():
    vth = lc.threshold_v(P)
    assert _growth_rate(0.99 * vth) < 0 < _growth_rate(1.01 * vth)


def test_two_constant_threshold_is_set_by_bend():
    two = replace(P, k11_pn=13.3, k33_pn=15.3)
    vth = lc.threshold_v(two)
    assert vth == pytest.approx(lc.threshold_v(P) * math.sqrt(15.3 / 14), rel=1e-12)
    th0 = [1e-4 * math.sin(math.pi * i / 48) for i in range(25)]
    flat = replace(two, pretilt_deg=0.0)
    for ratio, sign in ((0.99, -1), (1.01, 1)):
        th1, _ = lc.march(flat, th0, [(ratio * vth, 2e-3)], layers=48, dt=2.5e-6)
        assert (th1[-1] - th0[-1]) * sign > 0


# --- the spec's tables --------------------------------------------------------

# DCI-313 as written. The three transitions that end on grey 63 differ: the
# spec's scratch solver had grey 63 at 2.035 V, the converged value is 2.029 V
# (2.030 V by shooting), and so near threshold that is 17% in time.
SPEC_ENDING_ON_63 = {(0, 63): 100.7, (127, 63): 53.1, (191, 63): 35.7}
REAL_ENDING_ON_63 = {(0, 63): 118.2, (127, 63): 48.5, (191, 63): 34.6}


def test_grey_voltages(panel):
    for g, spec in tool.SPEC_VOLTS.items():
        assert panel.volts[g] == pytest.approx(spec, abs=0.04), g
    assert panel.volts[63] == pytest.approx(2.0285, abs=5e-4)
    # Grey 63 is 2.7% above threshold: a 194 ms first-mode time constant,
    # where the spec's 2.035 V gave 173 ms.
    assert 1 / lc.first_mode_rate(P, panel.volts[63]) == pytest.approx(0.194, rel=0.01)
    assert 1 / lc.first_mode_rate(P, 2.035) == pytest.approx(0.173, rel=0.01)


def test_plain_matrix_reproduces_the_spec_within_two_percent(panel):
    for (a, b), spec in tool.SPEC_PLAIN.items():
        got = panel.plain(a, b).t10_90_ms
        if (a, b) in SPEC_ENDING_ON_63:
            assert spec == SPEC_ENDING_ON_63[(a, b)]
            assert got == pytest.approx(REAL_ENDING_ON_63[(a, b)], rel=0.005), (a, b)
            assert abs(got / spec - 1) > 0.03, (a, b)
        else:
            assert got == pytest.approx(spec, rel=0.02), (a, b)


def test_one_frame_of_overdrive_lands_every_rise_and_no_fall_into_black(panel):
    table = lc.overdrive_table(panel, F120)
    for (a, b), (volts, _) in table.items():
        left = panel.overdriven(a, b, volts, F120).residual_percent
        if b > a:
            assert abs(left) < 0.5, (a, b)
        if (a, b) in tool.SPEC_RESIDUAL_120:
            assert volts == 0.0
            assert left == pytest.approx(tool.SPEC_RESIDUAL_120[(a, b)], abs=0.25), (a, b)
    got = panel.overdriven(0, 63, table[(0, 63)][0], F120, 0.01)
    assert got.t10_90_ms == pytest.approx(1.99, rel=0.02)


def test_the_120_hz_table_held_for_a_48_hz_frame(panel):
    for (a, b), (target, reached, v48, v120) in tool.SPEC_HELD_48.items():
        volts, _ = panel.overdrive_voltage(a, b, F120)
        assert volts == pytest.approx(v120, abs=0.012), (a, b)
        assert panel.overdrive_voltage(a, b, F48)[0] == pytest.approx(v48, abs=0.012), (a, b)
        assert panel.t[b] / panel.white * 100 == pytest.approx(target, abs=0.06)
        got = panel.end_of_frame(a, volts, F48) / panel.white * 100
        assert got == pytest.approx(reached, abs=0.25), (a, b)


def test_grid_convergence():
    fine = lc.Panel(P, layers=48, dt=2.5e-6)
    coarse = lc.Panel(P)
    for a, b in ((0, 255), (255, 0)):
        assert coarse.plain(a, b).t10_90_ms == pytest.approx(
            fine.plain(a, b).t10_90_ms, rel=0.01)
    v = [x.overdrive_voltage(0, 63, F120)[0] for x in (coarse, fine)]
    assert v[0] == pytest.approx(v[1], rel=0.002)


# --- overdrive: is the end-of-frame level monotone in the voltage? ------------

ALL_THREE = replace(P, k11_pn=13.3, k33_pn=15.3, redistribute_field=True)


@pytest.mark.parametrize("params,hold", [(P, "voltage"), (ALL_THREE, "charge")])
def test_end_of_frame_retardation_rises_with_the_voltage(params, hold):
    p = lc.Panel(params, hold=hold)
    for a in (0, 127, 255):
        for frame in (F120, F48):
            ds = [p.end_retardation(a, 0.5 * i, frame) for i in range(13)]
            assert all(y >= x for x, y in zip(ds, ds[1:])), (a, frame)


def test_transmission_is_not_monotone_above_the_white_voltage():
    """Where bisecting on transmission would fail: past a half wave of
    retardation more tilt means less light."""
    p = lc.Panel(replace(P, redistribute_field=True))
    assert p.volts[255] < P.v_max
    assert p.end_of_frame(255, 6.0, F48) < p.end_of_frame(255, p.volts[255], F48)
    assert p.end_retardation(255, 6.0, F48) > math.pi


def test_charge_hold_sags_and_voltage_hold_does_not(panel):
    held = lc.Panel(P, hold="charge")
    v, _ = panel.overdrive_voltage(0, 63, F120)
    # The same nominal voltage moves the pixel less when only charge is held.
    assert held.end_of_frame(0, v, F48) < panel.end_of_frame(0, v, F48)
    # A steady grey is unchanged: its capacitance has stopped moving.
    assert held.end_of_frame(127, held.volts[127], F48) == pytest.approx(held.t[127], rel=1e-6)


# --- variable refresh ---------------------------------------------------------

def test_vrr_study_orders_the_remedies(panel):
    for a, b in ((0, 63), (63, 127), (255, 191)):
        r = lc.vrr_study(panel, a, b)
        assert (r.short_table_miss > r.one_table_miss > r.two_table_miss
                > r.interpolated_miss > r.interpolated3_miss > 0), (a, b)
    worst = lc.vrr_study(panel, 0, 191)
    assert worst.one_table_miss == pytest.approx(43.3, abs=0.5)
    assert worst.two_table_miss == pytest.approx(36.7, abs=0.5)
    assert worst.interpolated3_miss == pytest.approx(2.1, abs=0.2)


# --- the independent working --------------------------------------------------

def test_the_tool_shares_no_code_with_twinkit():
    tree = ast.parse((ROOT / "tools" / "lc_response_tables.py").read_text())
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert names == {"__future__", "math", "sys"}


def test_tool_agrees_on_grey_voltages(panel, study):
    assert tool.vth(study.c) == pytest.approx(lc.threshold_v(P), rel=1e-9)
    assert tool.tau0(study.c) == pytest.approx(lc.tau0_s(P), rel=1e-9)
    fine = lc.grey_voltages(P, layers=96)
    for g in panel.levels:
        assert study.volts[g] == pytest.approx(panel.volts[g], abs=0.035), g
        assert study.volts[g] == pytest.approx(fine[g], abs=0.003), g   # converging on it


def test_tool_agrees_on_dynamics(panel, study):
    for a, b in ((0, 255), (255, 0), (63, 0)):
        assert study.plain_ms(a, b) == pytest.approx(panel.plain(a, b).t10_90_ms, rel=0.015), (a, b)
    for a, b in ((0, 63), (63, 127)):
        reached, v120, v48 = study.held(a, b, F120, F48)
        mine = panel.overdrive_voltage(a, b, F120)[0]
        assert v120 == pytest.approx(mine, rel=0.003), (a, b)
        assert v48 == pytest.approx(panel.overdrive_voltage(a, b, F48)[0], rel=0.003), (a, b)
        assert reached == pytest.approx(panel.end_of_frame(a, mine, F48) / panel.white * 100, abs=0.3)
    assert study.residual(255, 0, F120) == pytest.approx(
        panel.overdriven(255, 0, 0.0, F120).residual_percent, abs=0.2)


def test_tool_agrees_with_all_three_refinements():
    mine = lc.Panel(ALL_THREE, hold="charge")
    other = tool.Study(hold="charge", k11=13.3e-12, k33=15.3e-12, redistribute=True)
    assert other.volts[63] == pytest.approx(mine.volts[63], abs=0.004)
    assert other.volts[255] == pytest.approx(mine.volts[255], abs=0.04)
    assert other.plain_ms(255, 0) == pytest.approx(mine.plain(255, 0).t10_90_ms, rel=0.015)
    reached, v120, _ = other.held(0, 63, F120, F48)
    volts = mine.overdrive_voltage(0, 63, F120)[0]
    assert v120 == pytest.approx(volts, rel=0.005)
    assert reached == pytest.approx(mine.end_of_frame(0, volts, F48) / mine.white * 100, abs=0.6)


def test_module_is_pure():
    tree = ast.parse(Path(lc.__file__).read_text())
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert names == {"__future__", "math", "dataclasses"}


# --- per-frame settle and overdrive strength (DCI-313, second pass) ----------

def test_settle_counts_from_the_scan_and_holds_no_matter_how_long_the_frame(panel):
    plain = panel.plain(0, 255)
    short = lc.settle(panel, 0, 255, panel.volts[255], 1 / 360)
    long_ = lc.settle(panel, 0, 255, panel.volts[255], 1 / 48)
    # From the scan, so at least the 10 to 90 % time; the drive never changes,
    # so the hold does not matter beyond step splitting.
    assert short.settle_ms >= plain.t10_90_ms
    assert short.settle_ms == pytest.approx(long_.settle_ms, abs=0.02)
    assert long_.settled_in_hold and not short.settled_in_hold
    assert short.overshoot_of_white == 0.0


def test_settle_sees_the_overshoot_of_a_voltage_held_too_long(panel):
    v120, _ = panel.overdrive_voltage(63, 127, 1 / 120)
    right = lc.settle(panel, 63, 127, v120, 1 / 120)
    late = lc.settle(panel, 63, 127, v120, 1 / 48)
    assert right.settled_in_hold and right.overshoot_of_white < 0.1
    assert late.overshoot_of_white > 20 and not late.settled_in_hold
    assert right.at_next_scan_of_white == pytest.approx(panel.t[127] / panel.white * 100, abs=0.5)


def test_scaled_volts_runs_from_the_target_to_the_overdrive_voltage_and_clips(panel):
    od, _ = panel.overdrive_voltage(0, 63, 1 / 120)
    assert lc.scaled_volts(panel, 63, od, 0.0) == panel.volts[63]
    assert lc.scaled_volts(panel, 63, od, 1.0) == pytest.approx(od)
    assert panel.volts[63] < lc.scaled_volts(panel, 63, od, 0.5) < od
    assert lc.scaled_volts(panel, 63, 10.0, 1.0) == panel.p.v_max
    assert lc.scaled_volts(panel, 0, -1.0, 1.0) == 0.0


# --- the fit to a measured matrix (DCI-313, 2026-12-26) ----------------------
# Fitted values as stored in NvidiaGSync/backend/app/lc_fit.py, typed here so
# this file does not import a twin. NvidiaGSync's tests check they match.
FIT_GAMMA1, FIT_ABS_D_EPS, FIT_DN = 0.05352, 2.7569, 0.08573


@pytest.fixture(scope="module")
def fitted_matrix():
    p = lc.chen_2016_cell(FIT_GAMMA1 / 0.0595, -FIT_ABS_D_EPS, FIT_DN)
    return p, lc.fastest_drive_gtg(p)


def test_the_measured_matrix_is_typed_as_read():
    m = lc.CHEN_2016_GTG
    assert len(m) == 8 and all(len(r) == 8 for r in m)
    assert all(m[i][i] is None for i in range(8))
    cells = [x for r in m for x in r if x is not None]
    assert len(cells) == 56
    # The paper's stated average of its Table 1.
    assert sum(cells) / len(cells) == pytest.approx(1.29, abs=0.005)
    assert max(cells) == m[7][0] == 4.61


def test_the_fitted_model_meets_the_acceptance_bar(fitted_matrix):
    """The spec asked for 16 of 20 within 25 %; the matrix read has 56."""
    p, m = fitted_matrix
    rms, within, count = lc.gtg_misfit(m)
    assert count == 56
    assert within == 51
    assert within / count >= 16 / 20
    assert rms < 0.15
    # The published constants, unfitted, do worse: the fit did something.
    rms0, within0, _ = lc.gtg_misfit(lc.fastest_drive_gtg(lc.chen_2016_cell()))
    assert within0 == 40 and rms0 > rms


def test_the_fit_lands_near_the_threshold_it_was_not_given(fitted_matrix):
    p, _ = fitted_matrix
    assert abs(lc.threshold_v(p) - lc.CHEN_2016_VTH_V) < 0.15
    assert abs(lc.threshold_v(lc.chen_2016_cell()) - lc.CHEN_2016_VTH_V) > 0.2


def test_falls_into_black_are_slowest_in_model_and_measurement(fitted_matrix):
    """No undershoot below 0 V: in every row the fall to level 1 is the
    slowest change, and it slows as the start gets brighter, in both."""
    _, m = fitted_matrix
    for grid in (m, lc.CHEN_2016_GTG):
        col = [grid[a][0] for a in range(1, 8)]
        assert col == sorted(col)
        for a in range(1, 8):
            assert grid[a][0] == max(x for x in grid[a] if x is not None), a


def test_the_tool_agrees_on_the_fitted_matrix(fitted_matrix):
    _, m = fitted_matrix
    f = tool.FastestDrive(tool.chen_cell(FIT_GAMMA1, FIT_ABS_D_EPS, FIT_DN))
    for a, b in [(7, 0), (0, 7), (0, 1), (3, 4), (6, 7), (2, 1)]:
        assert f.ms(a, b) == pytest.approx(m[a][b], rel=0.01), (a, b)
