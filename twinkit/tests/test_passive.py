"""The fanless-box model (DCI-213): the Bessel fin against finite differences,
the pinned tables, the chimney's scaling and the energy balance."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest

from twinkit.thermal import passive as P

AREA = 0.182 * 0.178
RIM = P.disc_radius(AREA)
PAD = P.disc_radius(0.040 * 0.040)
SHELLS = {
    "plastic": (0.2, 0.0020, 8.1),
    "steel": (50.0, 0.0008, 52.2),
    "diecast": (96.0, 0.0020, 82.7),
    "aluminium": (200.0, 0.0015, 88.1),
}


def _tables():
    path = Path(__file__).resolve().parents[2] / "tools" / "passive_tables.py"
    spec = importlib.util.spec_from_file_location("passive_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _box(name: str, mount: str = "flat", vents: P.Vents | None = None) -> P.PassiveBox:
    k, t, _ = SHELLS[name]
    face = (
        P.Face(AREA, "up", AREA / (2 * (0.182 + 0.178)), 0.85)
        if mount == "flat"
        else P.Face(AREA, "vertical", 0.182, 0.85)
    )
    return P.PassiveBox((face,), P.Shell(k, t, PAD, RIM), vents, 3.0, 0.35, 210.0)


@pytest.mark.parametrize("name", SHELLS)
def test_the_closed_form_agrees_with_finite_differences(name):
    k, t, _ = SHELLS[name]
    fd = _tables().conductance(10.0, k, t)
    closed = P.spreading_conductance(10.0, P.Shell(k, t, PAD, RIM))
    assert closed == pytest.approx(fd, rel=1e-3)


@pytest.mark.parametrize("name", SHELLS)
def test_the_four_shell_efficiencies(name):
    k, t, expected = SHELLS[name]
    assert 100 * P.efficiency(10.0, P.Shell(k, t, PAD, RIM)) == pytest.approx(expected, abs=0.1)


def test_the_bessel_functions_against_known_values():
    # Abramowitz and Stegun table 9.8.
    assert P.bessel_i(0, 1.0) == pytest.approx(1.2660658778, rel=1e-9)
    assert P.bessel_i(1, 1.0) == pytest.approx(0.5651591040, rel=1e-9)
    assert P.bessel_k(0, 1.0) == pytest.approx(0.4210244382, rel=1e-9)
    assert P.bessel_k(1, 1.0) == pytest.approx(0.6019072302, rel=1e-9)


@pytest.mark.parametrize(
    "room,mount,watts", [(25, "flat", 7.66), (25, "vertical", 6.57), (35, "flat", 4.16), (35, "vertical", 3.62)]
)
def test_the_touch_limit_table(room, mount, watts):
    assert P.max_power(_box("aluminium", mount), room, 48.0) == pytest.approx(watts, rel=0.02)


@pytest.mark.parametrize(
    "room,mount,watts", [(25, "flat", 13.86), (25, "vertical", 12.89), (35, "flat", 12.19), (35, "vertical", 11.39)]
)
def test_the_junction_table(room, mount, watts):
    assert P.max_power(_box("aluminium", mount), room, 105.0, "junction") == pytest.approx(watts, rel=0.02)


def test_max_power_and_steady_agree():
    box = _box("aluminium")
    p = P.max_power(box, 25, 48)
    assert P.steady(box, p, 25).hotspot_c == pytest.approx(48, abs=0.02)
    p = P.max_power(box, 25, 105, "junction")
    assert P.steady(box, p, 25).junction_c == pytest.approx(105, abs=0.02)


@pytest.mark.parametrize("name", SHELLS)
@pytest.mark.parametrize("power", [0.0, 1.0, 6.0, 15.0])
@pytest.mark.parametrize("vented", [False, True])
def test_energy_balances_on_every_solve(name, power, vented):
    box = _box(name, vents=P.Vents(1e-3, 0.16) if vented else None)
    s = P.steady(box, power, 25.0)
    assert sum(s.split.values()) == pytest.approx(power, abs=1e-6)
    assert all(v >= 0 for v in s.split.values())
    assert s.conductance_w_k * (s.hotspot_c - 25.0) == pytest.approx(power, abs=1e-3)


def test_the_whole_surface_is_not_the_problem():
    faces = (
        P.Face(AREA, "up", AREA / (2 * (0.182 + 0.178)), 0.85),
        P.Face(AREA, "down", AREA / (2 * (0.182 + 0.178)), 0.85),
        P.Face(2 * (0.182 + 0.178) * 0.036, "vertical", 0.036, 0.85),
    )
    rise, radiated = P.isothermal_rise(faces, 7.0, 25.0)
    assert rise == pytest.approx(7.9, abs=0.1)
    assert radiated == pytest.approx(0.55, abs=0.01)


def test_the_chimney_scales_as_height_to_the_minus_third():
    low, high = P.Vents(1e-3, 0.030), P.Vents(1e-3, 0.160)
    a, b = P.chimney_rise(low, 6.0, 35.0), P.chimney_rise(high, 6.0, 35.0)
    assert a == pytest.approx(57.3, rel=0.01)
    assert b == pytest.approx(32.0, rel=0.01)
    # At one air density the ratio is exactly (160/30)^(1/3) = 1.75. The solve
    # takes density at each case's own mean air temperature, so the hotter,
    # thinner-aired low box comes out a little worse still.
    ta = 35.0 + 273.15
    rho_low, rho_high = P.air(ta + a / 2)["rho"], P.air(ta + b / 2)["rho"]
    assert (a / b) * (rho_low / rho_high) ** (2 / 3) == pytest.approx((160 / 30) ** (1 / 3), rel=1e-3)
    assert a / b == pytest.approx(1.79, abs=0.01)


def test_the_transient_reaches_the_steady_answer_and_the_burst_time():
    box = _box("aluminium")
    assert P.transient(box, 6.0, 25.0, 0.0) == pytest.approx(25.0)
    assert P.transient(box, 6.0, 25.0, 1e6) == pytest.approx(P.steady(box, 6.0, 25.0).hotspot_c)
    t = P.time_to_limit(box, 15.0, 25.0, 48.0)
    assert t == pytest.approx(450, rel=0.02)
    assert P.time_to_limit(box, 5.0, 25.0, 48.0) is None
    assert P.time_to_limit(box, 15.0, 50.0, 48.0) == 0.0
    tau = box.capacity_j_k / P.steady(box, 6.0, 25.0).conductance_w_k
    assert tau == pytest.approx(630, rel=0.05)


def test_the_profile_falls_from_the_pad_to_the_rim():
    shell = P.Shell(0.2, 0.002, PAD, RIM)
    values = [P.fin_theta_ratio(10.0, shell, r) for r in (0.0, PAD, 0.03, 0.05, RIM)]
    assert values[0] == values[1] == 1.0
    assert values == sorted(values, reverse=True)
    assert values[-1] < 1e-3


def test_no_third_party_import():
    import ast

    tree = ast.parse(Path(P.__file__).read_text())
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert names <= {"__future__", "math", "dataclasses", "functools"}
