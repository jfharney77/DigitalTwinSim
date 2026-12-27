"""``twinkit.fluids``: the shared coolant property table (DCI-125)."""

from __future__ import annotations

import functools

import pytest

import twinkit.fluids as fluids
from twinkit.fluids import DOWFROST_30V, ESTIMATES, FLUIDS, UNITS, WATER
from twinkit.testing import assert_engine_is_pure
from twinkit.units import DimensionError, parse, q


def _steps(fluid, n=200):
    lo, hi = fluids.t_range(fluid)
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


# --- the table ---------------------------------------------------------------

@pytest.mark.parametrize("fluid", FLUIDS, ids=lambda f: f.name)
def test_every_table_says_where_it_came_from(fluid):
    for field in ("name", "basis", "source", "url", "read", "note"):
        assert getattr(fluid, field).strip(), field
    assert fluid.url.startswith("https://")
    assert "2026-" in fluid.read, "the read date"
    assert len(fluid.rows) >= 3
    temps = [r.t_c for r in fluid.rows]
    assert temps == sorted(set(temps)), "rows in rising temperature order"


def test_the_dow_rows_are_the_printed_ones():
    """Form 180-01314-1019, page 3, 30 % by volume: all five rows."""
    assert "180-01314-1019" in DOWFROST_30V.source
    assert "30 %" in DOWFROST_30V.basis and "volume" in DOWFROST_30V.basis
    assert [tuple(r) for r in DOWFROST_30V.rows] == [
        (10.0, 1033.71, 3.821, 4.5068, 0.4344),
        (40.0, 1019.56, 3.903, 1.6295, 0.4622),
        (65.0, 1004.26, 3.972, 0.9144, 0.4771),
        (90.0, 985.77, 4.041, 0.6040, 0.4846),
        (120.0, 959.35, 4.123, 0.4246, 0.4838),
    ]
    # The reading that is a judgement is written down, not silent.
    assert "-10 (50)" in DOWFROST_30V.note
    assert "PG25" in DOWFROST_30V.note


# --- interpolation -----------------------------------------------------------

@pytest.mark.parametrize("fluid", FLUIDS, ids=lambda f: f.name)
def test_interpolation_passes_through_every_row_exactly(fluid):
    for row in fluid.rows:
        assert fluids.rho(fluid, row.t_c) == row.rho_kg_m3
        assert fluids.cp(fluid, row.t_c) == row.cp_kj_kg_k
        assert fluids.rho_cp(fluid, row.t_c) == row.rho_kg_m3 * row.cp_kj_kg_k
        assert fluids.mu(fluid, row.t_c) == pytest.approx(row.mu_mpa_s, rel=1e-12)
        if row.k_w_m_k is not None:
            assert fluids.conductivity(fluid, row.t_c) == row.k_w_m_k


def test_density_falls_and_specific_heat_rises_with_temperature():
    ts = _steps(DOWFROST_30V)
    rhos = [fluids.rho(DOWFROST_30V, t) for t in ts]
    cps = [fluids.cp(DOWFROST_30V, t) for t in ts]
    mus = [fluids.mu(DOWFROST_30V, t) for t in ts]
    assert all(a > b for a, b in zip(rhos, rhos[1:]))
    assert all(a < b for a, b in zip(cps, cps[1:]))
    assert all(a > b for a, b in zip(mus, mus[1:]))
    assert all(fluids.beta(DOWFROST_30V, t) > 0 for t in ts)


def test_heat_capacity_per_litre_barely_moves():
    """The finding: rho·cp varies by under 1.1 % from 10 to 65 °C, and by no
    more over the whole table, while density alone moves 7 %."""
    lo_range = [fluids.rho_cp(DOWFROST_30V, 10 + 55 * i / 200) for i in range(201)]
    assert (max(lo_range) - min(lo_range)) / min(lo_range) < 0.011
    whole = [fluids.rho_cp(DOWFROST_30V, t) for t in _steps(DOWFROST_30V)]
    assert (max(whole) - min(whole)) / min(whole) < 0.011
    assert fluids.rho_cp(DOWFROST_30V, 10) / 1000 == pytest.approx(3.950, abs=5e-4)
    assert fluids.rho_cp(DOWFROST_30V, 40) / 1000 == pytest.approx(3.979, abs=5e-4)
    assert fluids.rho_cp(DOWFROST_30V, 65) / 1000 == pytest.approx(3.989, abs=5e-4)
    assert fluids.rho(DOWFROST_30V, 10) / fluids.rho(DOWFROST_30V, 120) > 1.07


def test_expansion_at_forty_degrees():
    """5.4e-4 /K to two figures, and it is the slope of the density."""
    b = fluids.beta(DOWFROST_30V, 40.0)
    assert float(f"{b:.1e}") == 5.4e-4
    h = 1e-3
    slope = (fluids.rho(DOWFROST_30V, 40 + h) - fluids.rho(DOWFROST_30V, 40 - h)) / (2 * h)
    assert b == pytest.approx(-slope / fluids.rho(DOWFROST_30V, 40.0), rel=1e-6)


def test_a_three_row_table_is_a_quadratic():
    """The spec's case: three rows, one parabola. The Dow rows at 10, 40 and
    65 °C alone predict the 90 °C row's density to 0.01 kg/m³, which is why
    the wider table changes nothing a twin reads."""
    three = DOWFROST_30V._replace(rows=DOWFROST_30V.rows[:3])
    assert fluids.t_range(three) == (10.0, 65.0)
    for t in (10, 25, 40, 52.5, 65):
        assert fluids.rho(three, t) == pytest.approx(fluids.rho(DOWFROST_30V, t), abs=2e-3)
        assert fluids.cp(three, t) == pytest.approx(fluids.cp(DOWFROST_30V, t), abs=2e-4)
    with pytest.raises(ValueError):
        fluids.rho(three, 65.5)


@pytest.mark.parametrize("fn", [fluids.rho, fluids.cp, fluids.rho_cp, fluids.beta,
                                fluids.mu, fluids.conductivity],
                         ids=lambda f: f.__name__)
@pytest.mark.parametrize("t", [9.99, -10.0, 120.01, 200.0])
def test_out_of_range_raises(fn, t):
    with pytest.raises(ValueError, match="not extrapolated"):
        fn(DOWFROST_30V, t)


def test_a_column_that_was_not_read_raises():
    with pytest.raises(ValueError, match="no thermal conductivity"):
        fluids.conductivity(WATER, 40.0)


def test_water_agrees_with_the_rows_left_out():
    """NIST's rows at 20, 50 and 80 °C are not in the table; the curve
    through the five that are must land on them."""
    for t, rho, cp, mu in ((20.0, 998.21, 4.1841, 1.0016),
                           (50.0, 988.04, 4.1813, 0.54652),
                           (80.0, 971.79, 4.1968, 0.35405)):
        assert fluids.rho(WATER, t) == pytest.approx(rho, rel=1e-4)
        assert fluids.cp(WATER, t) == pytest.approx(cp, rel=5e-4)
        assert fluids.mu(WATER, t) == pytest.approx(mu, rel=2e-3)


# --- units -------------------------------------------------------------------

def test_every_declared_unit_parses():
    assert set(UNITS) == {"t_c", "rho", "cp", "rho_cp", "beta", "mu", "conductivity"}
    for name, unit in UNITS.items():
        parse(unit)


def test_the_functions_carry_the_units_they_declare():
    """rho × cp is rho_cp; rho_cp × a volume flow × a rise is a power; beta
    × a rise is a pure number. Checked by the dimension algebra, with the
    numbers the functions return."""
    t = 40.0
    rho = q(fluids.rho(DOWFROST_30V, t), UNITS["rho"])
    cp = q(fluids.cp(DOWFROST_30V, t), UNITS["cp"])
    rho_cp = q(fluids.rho_cp(DOWFROST_30V, t), UNITS["rho_cp"])
    (rho * cp).check_unit(UNITS["rho_cp"], "rho x cp")
    assert (rho * cp - rho_cp).v == 0.0

    flow = q(0.340 / 60.0, "m³/s")
    rise = q(10.0, "K")
    heat = rho_cp * flow * rise
    heat.check_unit("kW", "rho_cp x flow x rise")
    assert heat.v == pytest.approx(225.5, abs=0.1)

    swell = q(fluids.beta(DOWFROST_30V, t), UNITS["beta"]) * rise
    assert float(swell) == pytest.approx(5.4e-3, rel=0.01)   # float() needs a pure number

    with pytest.raises(DimensionError):
        rho + cp
    with pytest.raises(Exception):
        float(rho)                                     # a density is not a pure number


# --- estimates ---------------------------------------------------------------

def test_no_twin_is_left_on_an_estimate():
    """PhysicsCDU was the last (1.04 kg/L, 3.8 kJ/(kg·K)); it moved to the
    table in December 2026. A new estimate needs a label and a reason."""
    assert ESTIMATES == ()
    est = fluids.Estimate("x estimate", "y", 1000.0, 4.0, "an estimate, not from any table")
    assert not hasattr(est, "rows") and not hasattr(est, "source")
    with pytest.raises(AttributeError):
        fluids.rho(est, 40.0)                          # the functions take tables only


def test_the_old_cdu_figures_were_wrong_twice_and_right_per_litre():
    """The item's finding, kept as a test on the figures PhysicsCDU ran on
    until December 2026 (written here, since nothing reads them now): the
    density is above every Dow row and the specific heat below every one,
    and their product is within 1 % of Dow's at 40 °C."""
    old_rho_kg_m3, old_cp = 1040.0, 3.8
    assert old_rho_kg_m3 > max(r.rho_kg_m3 for r in DOWFROST_30V.rows)
    assert old_cp < min(r.cp_kj_kg_k for r in DOWFROST_30V.rows)
    per_litre = old_rho_kg_m3 * old_cp
    assert per_litre / fluids.rho_cp(DOWFROST_30V, 40.0) == pytest.approx(0.993, abs=0.001)


# --- the audit ---------------------------------------------------------------

@functools.lru_cache(maxsize=None)
def _audit():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "tools" / "fluid_audit.py"
    spec = importlib.util.spec_from_file_location("fluid_audit", path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["fluid_audit"] = module
    spec.loader.exec_module(module)
    module.audit = functools.lru_cache(maxsize=None)(module.audit)   # one scan
    return module


def test_no_backend_types_a_coolant_property():
    """``tools/fluid_audit.py --check`` as a test, so CI fails on a new one."""
    audit = _audit()
    bad = audit.errors(audit.audit())
    assert not bad, "\n".join(
        f"{f.component}/backend/app/{f.file}:{f.line} {f.name} = {f.value}" for f in bad)


def test_every_allowed_water_literal_still_exists():
    """An allow-list entry for a line that is gone is a hole for a new one."""
    audit = _audit()
    found = {(f.component, f.file, f.name) for f in audit.audit() if f.allowed}
    assert found == set(audit.ALLOWED)


def test_the_six_liquid_cooled_twins_read_the_shared_module():
    audit = _audit()
    by_component = {c: names for c, _file, names in audit.readers()}
    for twin in ("DellPowerEdgeM9825", "DellPowerEdgeXE8812", "DellPowerEdgeXE9685L",
                 "DellPowerSwitchSN6600", "DellIR7000"):
        assert by_component.get(twin) == ["DOWFROST_30V"], twin
    cdu = [names for c, _file, names in audit.readers() if c == "PhysicsCDU"]
    assert ["DOWFROST_30V"] in cdu
    assert not any(n.startswith(audit.ESTIMATE_PREFIX) for c, _f, names in audit.readers()
                   for n in names)


@pytest.mark.parametrize("source,kind", [
    ("COOLANT_CP_J_PER_KG_K = 3800.0", "glycol"),
    ("COOLANT_DENSITY_KG_PER_L = 1.02", "glycol"),
    ("PG25_RHO = 1.04", "glycol"),
    ("glycolSpecificHeat = 3.9", "glycol"),
    ("CONSTANTS = {'cp_pg25': Constant(value=3.8, unit='kJ/(kg·K)')}", "glycol"),
    ("CONSTANTS = {'rho_pg25': Constant(1.04, 'kg/L')}", "glycol"),
    ("x = dict(fluid_density=1020 / 1000)", "glycol"),
    ("WATER_CP = 4186", "water"),
    ("COOLANT_RHO, COOLANT_CP = 1.02, 3900", "glycol"),
])
def test_the_audit_catches_a_typed_figure(source, kind):
    audit = _audit()
    found = audit.scan_source(source, "Toy", "engine.py")
    assert found and all(f.kind == kind and not f.allowed for f in found), found


@pytest.mark.parametrize("source", [
    "COOLANT_CP_J_PER_KG_K = fluids.cp(COOLANT_FLUID, 40.0) * 1000.0",
    "cp_pg = C('cp_pg25')",
    "POWER_DENSITY_KW = 120",
    "AIR_DENSITY = 1.2",
    "RACK_DENSITY = 72",
    "CPU_WATTS = 350",
    "CONSTANTS = {'cp_pg25': Constant(value=EST.cp_kj_kg_k, unit='kJ/(kg·K)')}",
    "COOLANT_FLOW_LPM = 120",
])
def test_the_audit_leaves_everything_else_alone(source):
    assert _audit().scan_source(source, "Toy", "engine.py") == []


# --- purity ------------------------------------------------------------------

def test_the_module_is_pure():
    assert_engine_is_pure(fluids)
