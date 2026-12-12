"""``twinkit.aisle``: the contained-aisle pressure and flow balance (DCI-078).

The table pinned below was recomputed by an independent script (a bisection
on the server flow, not on the pressure) before this module existed; see
``DellPowerEdgeR760Thermal/spec_aisle.md`` §6 for where it differs from the
spec's printed table in the last digit.
"""

from __future__ import annotations

import random

import pytest

import twinkit.aisle as aisle
from twinkit.aisle import (
    AisleParams,
    least_operating_point,
    operating_points,
    point,
    ramp_controller,
    residual,
    solve_pressure,
)
from twinkit.testing import assert_engine_is_pure

RHO, CP = 1.18, 1006.0
CTRL = ramp_controller(0.08, 25.0, 0.6, 1.8)


def _row(area: float, supply: float) -> AisleParams:
    return AisleParams(heat_w=100e3, supply_c=22.0, supply_m3s=supply,
                       leak_area_m2=area, design_rise_k=15.0, shutoff_pa=100.0)


#: (A m², Q_c m³/s) -> (ω, p Pa, Q_s, Q_l, r %, T_in °C, fan power vs ω = 1)
TABLE = [
    ((0.25, 6.0), (1.000, +2.50, 5.69, +0.31, 0.0, 22.0, 1.00)),
    ((0.25, 5.2), (1.000, -2.85, 5.54, -0.34, 6.1, 23.0, 1.00)),
    ((0.25, 4.4), (1.000, -15.16, 5.17, -0.77, 14.9, 24.9, 1.00)),
    ((0.5, 4.8), (1.000, -3.31, 5.52, -0.72, 13.1, 24.3, 1.00)),
    # The spec printed ω 1.227, p −23.53 and 1.85 here; two independent
    # solutions give the values below.
    ((0.5, 4.4), (1.226, -23.50, 6.33, -1.93, 30.4, 27.8, 1.84)),
    ((1.0, 4.8), (1.000, -0.99, 5.59, -0.79, 14.1, 24.5, 1.00)),
    # The spec printed p −15.44 here.
    ((1.0, 4.4), (1.395, -15.43, 7.52, -3.12, 41.5, 29.9, 2.72)),
]


def test_nominal_flow_is_the_spec_figure():
    p = _row(0.25, 6.0)
    assert round(aisle._q_nom(p), 3) == 5.616
    assert round(p.shutoff_pa / aisle._q_nom(p) ** 2, 3) == 3.171


@pytest.mark.parametrize("args,row", TABLE, ids=[f"A{a}-Qc{q}" for (a, q), _ in TABLE])
def test_the_table_reproduces_to_the_printed_precision(args, row):
    p = _row(*args)
    pt = least_operating_point(p, CTRL, 0.6, 1.8)
    got = (
        f"{pt.omega:.3f}", f"{pt.pressure_pa:+.2f}", f"{pt.server_m3s:.2f}",
        f"{pt.leak_m3s:+.2f}", f"{100 * pt.recirc_frac:.1f}", f"{pt.inlet_c:.1f}",
        f"{pt.fan_power_rel:.2f}",
    )
    want = (
        f"{row[0]:.3f}", f"{row[1]:+.2f}", f"{row[2]:.2f}", f"{row[3]:+.2f}",
        f"{row[4]:.1f}", f"{row[5]:.1f}", f"{row[6]:.2f}",
    )
    assert got == want


@pytest.mark.parametrize("args,row", TABLE, ids=[f"A{a}-Qc{q}" for (a, q), _ in TABLE])
def test_least_operating_point_is_the_first_fixed_point_on_the_grid(args, row):
    p = _row(*args)
    ops = operating_points(p, CTRL, 0.6, 1.8)
    assert len(ops) == 1, "each table row has exactly one fixed point"
    least = least_operating_point(p, CTRL, 0.6, 1.8)
    # The iteration stops at |Δω| < 1e-6 from below; the grid point is refined
    # by bisection to a double's resolution.
    assert least.omega == pytest.approx(ops[0].omega, abs=1e-5)
    assert least.omega <= ops[0].omega + 1e-12


def test_the_closed_form_checks_on_the_last_row():
    # 84.24 K·m³/s × (1/4.4 − 1/7.52) = 7.94 K, as the spec works it.
    p = _row(1.0, 4.4)
    pt = least_operating_point(p, CTRL, 0.6, 1.8)
    k = p.heat_w / (RHO * CP)
    assert round(k, 2) == 84.24
    assert round(k * (1 / 4.4 - 1 / pt.server_m3s), 2) == round(pt.inlet_c - 22.0, 2)


def test_the_leaky_row_at_fixed_speed_is_the_spec_reading():
    # "at ω = 1 it would sit at 20.8 % recirculation and 26.0 °C"
    pt = point(_row(1.0, 4.4), 1.0)
    assert round(100 * pt.recirc_frac, 1) == 20.8
    assert round(pt.inlet_c, 1) == 26.0


# --- the solve, on parameters nobody chose ------------------------------------

def _random_params(rng: random.Random) -> tuple[AisleParams, float]:
    heat = rng.uniform(1e3, 1e6)
    params = AisleParams(
        heat_w=heat,
        supply_c=rng.uniform(15.0, 35.0),
        supply_m3s=rng.uniform(0.05, 3.0) * heat / (RHO * CP * 15.0),
        leak_area_m2=rng.choice([0.0, rng.uniform(1e-4, 5.0)]),
        design_rise_k=rng.uniform(5.0, 30.0),
        shutoff_pa=rng.uniform(10.0, 2000.0),
        discharge_coeff=rng.uniform(0.5, 0.9),
        rho=rng.uniform(0.9, 1.3),
        cp=rng.uniform(1000.0, 1010.0),
    )
    return params, rng.uniform(0.05, 2.0)


def test_solve_pressure_returns_the_unique_root_for_10000_random_rows():
    rng = random.Random(78)
    worst = 0.0
    for _ in range(10_000):
        p, omega = _random_params(rng)
        root = solve_pressure(p, omega)
        r = residual(p, omega, root)
        worst = max(worst, abs(r))
        assert abs(r) < 1e-9, (p, omega, root, r)
        # Uniqueness: f is strictly increasing (spec_aisle.md §3), and the
        # sign of f on each side of the root agrees with that.
        stall = -p.shutoff_pa * omega * omega
        for frac in (0.25, 0.5, 0.75):
            below = root - frac * (root - stall)
            if below < root:
                assert residual(p, omega, below) < 0
        above = root + max(1.0, abs(root))
        assert residual(p, omega, above) > 0
    assert worst < 1e-9


def test_energy_closes_in_the_starved_branch_for_any_speed():
    rng = random.Random(2026)
    checked = 0
    for _ in range(2_000):
        p, omega = _random_params(rng)
        pt = point(p, omega)
        if pt.pressure_pa >= 0 or pt.server_m3s <= 0:
            continue
        checked += 1
        t_out = pt.inlet_c + p.heat_w / (p.rho * p.cp * pt.server_m3s)
        closed = p.supply_c + p.heat_w / (p.rho * p.cp * p.supply_m3s)
        assert abs(t_out - closed) < 1e-9
        assert abs(pt.exhaust_c - closed) < 1e-9
        # The cooling units take back Q_c at T_out and remove P.
        removed = p.rho * p.cp * p.supply_m3s * (t_out - p.supply_c)
        assert removed == pytest.approx(p.heat_w, rel=1e-12)
        # The closed form is the mixing computation.
        q_r = -pt.leak_m3s
        mixed = (p.supply_m3s * p.supply_c + q_r * t_out) / pt.server_m3s
        assert abs(mixed - pt.inlet_c) < 1e-9
        assert pt.recirc_frac == pytest.approx(1 - p.supply_m3s / pt.server_m3s, abs=1e-12)
    assert checked > 500


def test_mass_balance_and_bypass_branch():
    rng = random.Random(7)
    for _ in range(2_000):
        p, omega = _random_params(rng)
        pt = point(p, omega)
        assert pt.server_m3s + pt.leak_m3s == pytest.approx(p.supply_m3s, rel=1e-12)
        if pt.pressure_pa >= 0:
            assert pt.inlet_c == p.supply_c
            assert pt.recirc_frac == 0
            assert pt.leak_m3s >= -1e-12


def test_inlet_is_nondecreasing_in_fan_speed():
    rng = random.Random(11)
    for _ in range(300):
        p, _ = _random_params(rng)
        last = None
        for i in range(0, 201):
            pt = point(p, 0.05 + 1.95 * i / 200)
            if last is not None:
                assert pt.inlet_c >= last - 1e-9
                assert pt.server_m3s >= 0
            last = pt.inlet_c


def test_pressure_falls_and_server_flow_rises_with_speed():
    p = _row(1.0, 4.4)
    pts = [point(p, 0.6 + 0.01 * i) for i in range(121)]
    assert all(b.pressure_pa < a.pressure_pa for a, b in zip(pts, pts[1:]))
    assert all(b.server_m3s > a.server_m3s for a, b in zip(pts, pts[1:]))


def test_inlet_is_bounded_by_the_exhaust_of_the_supply_alone():
    p = _row(1.0, 4.4)
    bound = 22.0 + p.heat_w / (RHO * CP * 4.4)
    for w in (1.0, 2.0, 5.0, 20.0):
        assert point(p, w).inlet_c < bound


def test_a_sealed_aisle_has_no_leak_and_the_servers_take_the_supply():
    p = AisleParams(heat_w=1e5, supply_c=22.0, supply_m3s=4.4, leak_area_m2=0.0,
                    design_rise_k=15.0, shutoff_pa=100.0)
    for w in (0.6, 1.0, 1.4):
        pt = point(p, w)
        assert pt.server_m3s == pytest.approx(4.4, rel=1e-12)
        assert pt.inlet_c == 22.0


def test_more_supply_never_warms_the_inlet():
    for area in (0.25, 0.5, 1.0):
        temps = [point(_row(area, 3.0 + 0.1 * i), 1.0).inlet_c for i in range(40)]
        assert all(b <= a + 1e-12 for a, b in zip(temps, temps[1:]))


def test_module_is_pure():
    assert_engine_is_pure(aisle)
