"""``twinkit.air``: the shared dry-air property table (DCI-403)."""

from __future__ import annotations

import pytest

import twinkit.air as air
from twinkit.air import DRY_AIR, KELVIN, UNITS
from twinkit.testing import assert_engine_is_pure
from twinkit.units import parse, q


def test_the_table_says_where_it_came_from():
    for field in ("name", "basis", "source", "url", "read", "note"):
        assert getattr(DRY_AIR, field).strip(), field
    assert DRY_AIR.url == "https://www.engineeringtoolbox.com/dry-air-properties-d_973.html"
    assert "2026-12-17" in DRY_AIR.read
    assert "no underlying reference" in DRY_AIR.note
    temps = [r.t_k for r in DRY_AIR.rows]
    assert temps == sorted(set(temps))


def test_three_rows_are_the_printed_ones():
    """275, 300 and 350 K as the page prints them: ν in 10⁻⁵ m²/s, thermal
    conductivity in 10⁻⁵ kW/(m·K), Prandtl number."""
    printed = {
        275.0: (1.343, 2.428, 0.713),
        300.0: (1.568, 2.624, 0.707),
        350.0: (2.056, 3.003, 0.697),
    }
    rows = {r.t_k: (r.nu_1e5, r.k_1e2, r.pr) for r in DRY_AIR.rows}
    for t_k, want in printed.items():
        assert rows[t_k] == want
        t_c = t_k - KELVIN
        assert air.nu(t_c) == pytest.approx(want[0] * 1e-5, rel=1e-12)
        assert air.k(t_c) == pytest.approx(want[1] * 1e-2, rel=1e-12)
        assert air.pr(t_c) == pytest.approx(want[2], rel=1e-12)


def test_the_conductivity_column_is_read_in_watts():
    """The page heads it 10⁻⁵ kW/(m·K); air at room temperature conducts
    about 0.026 W/(m·K), not 26 and not 0.000026."""
    assert air.k(300.0 - KELVIN) == pytest.approx(0.02624, rel=1e-12)


def test_the_range_covers_zero_to_eighty_and_nothing_is_extrapolated():
    lo, hi = air.t_range()
    assert lo == pytest.approx(-23.15) and hi == pytest.approx(126.85)
    for t in (0.0, 25.0, 40.0, 80.0):
        assert air.nu(t) > 0 and air.k(t) > 0 and 0.68 < air.pr(t) < 0.72
    for fn in (air.nu, air.k, air.pr, air.beta):
        for t in (-23.2, -40.0, 126.9, 200.0):
            with pytest.raises(ValueError, match="not extrapolated"):
                fn(t)


def test_between_rows_the_value_is_on_the_chord():
    mid = (300.0 + 325.0) / 2 - KELVIN
    assert air.nu(mid) == pytest.approx((1.568 + 1.807) / 2 * 1e-5, rel=1e-12)
    assert air.k(mid) == pytest.approx((2.624 + 2.816) / 2 * 1e-2, rel=1e-12)
    assert air.pr(mid) == pytest.approx((0.707 + 0.701) / 2, rel=1e-12)


def test_the_columns_move_the_way_air_does():
    ts = [-23.15 + 150.0 * i / 300 for i in range(301)]
    nus = [air.nu(t) for t in ts]
    ks = [air.k(t) for t in ts]
    prs = [air.pr(t) for t in ts]
    assert all(a < b for a, b in zip(nus, nus[1:]))
    assert all(a < b for a, b in zip(ks, ks[1:]))
    assert all(a > b for a, b in zip(prs, prs[1:]))


def test_the_viscosity_column_agrees_with_sutherland_over_ideal_gas_density():
    """An independent check that the rows were transcribed in the right
    units: Sutherland's law for μ (1.716e-5 Pa·s at 273.15 K, S = 110.4 K)
    over ρ = p / (R T) at 101,325 Pa. Rows within 0.1 %, chords within 0.3 %."""
    def sutherland(t_k):
        mu = 1.716e-5 * (t_k / 273.15) ** 1.5 * (273.15 + 110.4) / (t_k + 110.4)
        return mu / (101325.0 / (287.05 * t_k))

    for row in DRY_AIR.rows:
        assert row.nu_1e5 * 1e-5 == pytest.approx(sutherland(row.t_k), rel=1e-3)
    for i in range(301):
        t_k = 250.0 + 150.0 * i / 300
        assert air.nu(t_k - KELVIN) == pytest.approx(sutherland(t_k), rel=3e-3)


def test_beta_is_the_ideal_gas_value():
    assert air.beta(26.85) == pytest.approx(1 / 300.0, rel=1e-12)


def test_units_parse_and_a_rayleigh_number_is_a_pure_number():
    assert set(UNITS) == {"t_c", "nu", "k", "pr", "beta"}
    for unit in UNITS.values():
        parse(unit)
    t = 35.0
    nu = q(air.nu(t), UNITS["nu"])
    ra = (q(9.80665, "m/s²") * q(air.beta(t), UNITS["beta"]) * q(20.0, "K")
          * q(2.2, "m") * q(2.2, "m") * q(2.2, "m") * air.pr(t) / (nu * nu))
    assert 1e10 < float(ra) < 3e10          # float() needs a pure number


def test_the_module_is_pure():
    assert_engine_is_pure(air)


# --- density: the standard atmosphere and the ideal gas law (DCI-320) --------

from twinkit.air import ATMOSPHERE_UNITS, STANDARD_ATMOSPHERE  # noqa: E402


def test_the_atmosphere_says_where_it_came_from():
    for field in STANDARD_ATMOSPHERE._fields:
        assert getattr(STANDARD_ATMOSPHERE, field).strip(), field
    assert "2026-12-19" in STANDARD_ATMOSPHERE.read
    assert "not opened" in STANDARD_ATMOSPHERE.note
    assert STANDARD_ATMOSPHERE.url.startswith("https://www.engineeringtoolbox.com/")
    # The coefficient is the lapse rate over the sea-level temperature.
    assert 0.0065 / 288.15 == pytest.approx(2.25577e-5, rel=1e-6)


#: (altitude m, kPa) recomputed here from the printed formula, to 0.01 kPa.
STANDARD_PRESSURES = [
    (0.0, 101.325),
    (1000.0, 89.875),
    (1609.0, 83.427),
    (2500.0, 74.683),
    (3000.0, 70.109),
]


@pytest.mark.parametrize("altitude_m,kpa", STANDARD_PRESSURES)
def test_the_standard_atmosphere_at_five_altitudes(altitude_m, kpa):
    assert air.p_atm_kpa(altitude_m) == pytest.approx(kpa, abs=0.005)
    by_hand = 101.325 * (1 - 2.25577e-5 * altitude_m) ** 5.25588
    assert air.p_atm_kpa(altitude_m) == pytest.approx(by_hand, rel=1e-12)


def test_the_page_s_own_worked_example():
    """Engineering ToolBox: 'The air pressure at altitude 10000 m ... = 26436 Pa'."""
    assert air.p_atm_kpa(10000.0) * 1000.0 == pytest.approx(26436.0, abs=1.0)


#: The catalog item's table: site, inlet, true density, the twins' density
#: (1.2 with the 9 % per km rule), and the twins' exhaust rise against true.
SPEC_TABLE = [
    (0.0, 22.0, 1.196, 1.200, -0.3),
    (0.0, 35.0, 1.146, 1.200, -4.5),
    (0.0, 45.0, 1.110, 1.200, -7.5),
    (0.0, 55.0, 1.076, 1.200, -10.4),
    (0.0, -25.0, 1.422, 1.200, +18.5),
    (1609.0, 22.0, 0.985, 1.026, -4.0),
    (2500.0, 35.0, 0.844, 0.930, -9.2),
    (3000.0, 55.0, 0.744, 0.876, -15.0),
]


@pytest.mark.parametrize("altitude_m,inlet_c,true_rho,twins_rho,rise_error_pct", SPEC_TABLE)
def test_the_density_table(altitude_m, inlet_c, true_rho, twins_rho, rise_error_pct):
    rho = air.density(altitude_m, inlet_c)
    assert rho == pytest.approx(true_rho, abs=0.001)
    constant = 1.2 * (1.0 - 0.09 * altitude_m / 1000.0)
    assert constant == pytest.approx(twins_rho, abs=0.001)
    # Exhaust rise is P / (rho cp V): a density too high gives a rise too low.
    assert (rho / constant - 1.0) * 100.0 == pytest.approx(rise_error_pct, abs=0.06)


def test_the_reference_is_the_twins_constant_to_half_a_percent():
    assert air.density(0.0, 20.0) == pytest.approx(1.2041, abs=5e-5)   # Wikipedia's figure
    assert air.density() == air.density(0.0, 20.0)
    assert air.density(0.0, 20.0) / 1.2 == pytest.approx(1.0, abs=0.005)
    assert air.density_ratio(0.0, 20.0) == 1.0
    assert air.density(0.0, 15.0) == pytest.approx(1.225, abs=0.0005)  # ISA sea level


def test_density_falls_with_altitude_and_with_inlet_temperature():
    alts = [-500.0 + 11500.0 * i / 200 for i in range(201)]
    temps = [-40.0 + 110.0 * i / 200 for i in range(201)]
    for t in (-25.0, 20.0, 55.0):
        rhos = [air.density(a, t) for a in alts]
        assert all(a > b for a, b in zip(rhos, rhos[1:]))
    for a in (0.0, 1609.0, 3000.0):
        rhos = [air.density(a, t) for t in temps]
        assert all(x > y for x, y in zip(rhos, rhos[1:]))


def test_the_nine_percent_rule_understates_the_loss_at_a_fixed_inlet():
    """At a held inlet temperature density follows pressure: 11.3 % down at
    1,000 m and 26.3 % at 2,500 m, against the rule's 9 and 22.5 %."""
    assert (1 - air.pressure_ratio(1000.0)) * 100 == pytest.approx(11.3, abs=0.05)
    assert (1 - air.pressure_ratio(2500.0)) * 100 == pytest.approx(26.3, abs=0.05)
    for t in (22.0, 35.0):
        assert air.density(2500.0, t) / air.density(0.0, t) == pytest.approx(
            air.pressure_ratio(2500.0), rel=1e-12)
    # The rule is nearer the standard atmosphere's own density, whose air
    # also cools 6.5 K per km: 9.3 % at 1,000 m and 21.9 % at 2,500 m.
    for h, loss in ((1000.0, 9.3), (2500.0, 21.9)):
        isa = air.density(h, 15.0 - 6.5 * h / 1000.0) / air.density(0.0, 15.0)
        assert (1 - isa) * 100 == pytest.approx(loss, abs=0.05)


def test_the_acceptance_figures_for_a_switch_to_ideal_gas():
    """Same power and fan volume: the rise scales as 1 / density. Against the
    constant 1.2 the rise is 11.6 % larger at a 55 °C inlet and smaller
    (by 15.6 %) at -25 °C."""
    assert (1.2 / air.density(0.0, 55.0) - 1) * 100 == pytest.approx(11.6, abs=0.05)
    assert (1.2 / air.density(0.0, -25.0) - 1) * 100 == pytest.approx(-15.6, abs=0.05)


def test_nothing_outside_the_troposphere_and_nothing_below_absolute_zero():
    for h in (-501.0, 11000.5, 20000.0):
        with pytest.raises(ValueError, match="not extrapolated"):
            air.p_atm_kpa(h)
        with pytest.raises(ValueError, match="not extrapolated"):
            air.density(h, 20.0)
    with pytest.raises(ValueError, match="absolute zero"):
        air.density(0.0, -273.15)
    assert air.p_atm_kpa(-500.0) > 101.325 > air.p_atm_kpa(11000.0) > 22.0


def test_the_humidity_figures_in_the_docstring():
    """Moist air is less dense by p_v (1 - R_d / R_v) / p. Vapour pressure by
    the Magnus formula (6.1094 hPa, 17.625, 243.04 °C)."""
    import math

    def loss_pct(t_c, rh):
        p_v = rh * 610.94 * math.exp(17.625 * t_c / (t_c + 243.04))
        return p_v * (1 - 287.05 / 461.495) / 101325.0 * 100.0

    assert loss_pct(25.0, 0.60) == pytest.approx(0.7, abs=0.05)
    assert loss_pct(35.0, 0.60) == pytest.approx(1.3, abs=0.05)
    assert "0.7 %" in air.__doc__ and "1.3 %" in air.__doc__


def test_the_density_units_parse_and_a_rise_is_in_kelvin():
    for unit in ATMOSPHERE_UNITS.values():
        parse(unit)
    rise = q(1000.0, "W") / (q(air.density(0.0, 35.0), ATMOSPHERE_UNITS["density"])
                             * q(air.CP_AIR, ATMOSPHERE_UNITS["CP_AIR"])
                             * q(100.0 * 0.000471947, "m³/s"))      # 100 CFM
    assert float(rise / q(1.0, "K")) == pytest.approx(18.4, abs=0.1)


# --- the audit: no new backend types its own air density ---------------------

def _air_audit():
    import importlib.util
    import sys
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "tools" / "check_air_constants.py"
    spec = importlib.util.spec_from_file_location("check_air_constants", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_air_constants"] = module
    spec.loader.exec_module(module)
    return module


def test_no_backend_types_a_new_air_density():
    """``tools/check_air_constants.py --check`` as a test."""
    audit = _air_audit()
    found = audit.audit()
    bad = audit.errors(found)
    assert not bad, "\n".join(
        f"{f.component}/backend/app/{f.file}:{f.line} {f.name} = {f.value}" for f in bad)
    # An allow-list row for a literal that is gone is a hole for a new one.
    assert {(f.component, f.file, f.name) for f in found} == set(audit.ALLOWED)
    # All six sites the catalog item names now name twinkit.air's
    # constant-mode figure (2026-12-26) and are read as adopters.
    seen = {(f.component, f.name) for f in found}
    assert ("DellPowerEdgeR760Thermal", "air_density_sl") not in seen
    readers = {component for component, _ in audit.readers()}
    assert {"PhysicsXR", "PhysicsMX7000", "DellIDRAC", "DellPowerEdgeR6725",
            "DellAlienwareArea51", "DellPowerEdgeR760Thermal"} <= readers


def test_the_constant_mode_is_twinkits_and_bit_for_bit():
    """What the twins typed, named once: 1.2, 0.09, and the products they
    folded it into, all identical as floats."""
    assert air.CONSTANT_DENSITY == 1.2 and air.CONSTANT_LAPSE_PER_KM == 0.09
    assert air.CONSTANT_DENSITY * air.CP_AIR == 1.2 * 1005 == 1206.0
    assert air.CONSTANT_DENSITY * air.CP_AIR * 0.000471947 == 1.2 * 1005 * 0.000471947
    for h in (0, 900, 1609, 2500, 3000):
        assert air.constant_density(h) == 1.2 * (1.0 - 0.09 * h / 1000.0)
    assert abs(air.CONSTANT_DENSITY / air.density(0.0, 20.0) - 1) < 0.0035


@pytest.mark.parametrize("source,kind", [
    ("RHO_AIR = 1.2", "density"),
    ("AIR_DENSITY_KG_M3: float = 1.15", "density"),
    ("CONSTANTS = {'air_density_sl': Constant(value=1.2, unit='kg/m³')}", "density"),
    ("CONSTANTS = {'air_density': Constant(1.2, 'kg/m3', 'copied')}", "density"),
    ("CONSTANTS = {'altitude_density_per_km': Constant(value=0.09, unit='1/km')}", "lapse"),
    ("AIR_W_PER_CFM_K = 1.2 * 1005 * 0.000471947", "product"),
    ("HEAT_PER_M3_K = 1.16 * 1005.0", "product"),
    ("AIR_J_PER_M3_K = 1206.0", "product"),
])
def test_the_audit_catches_a_typed_density(source, kind):
    found = _air_audit().scan_source(source, "Toy", "engine.py")
    assert found and all(f.kind == kind and not f.allowed for f in found), found


@pytest.mark.parametrize("source", [
    "RHO_AIR = air.density(ALTITUDE_M, INLET_C)",
    "rho = C('air_density_sl')",
    "POWER_DENSITY_KW = 120",
    "COOLANT_DENSITY = 1.02",
    "CP_AIR = 1005.0",
    "AIR_RISE_K = 20.0",
    "RACK_UNITS = 1206",
    "FAN_COUNT, FAN_W = 6, 1.2",
])
def test_the_air_audit_leaves_everything_else_alone(source):
    assert _air_audit().scan_source(source, "Toy", "engine.py") == []


def test_the_check_fails_on_a_planted_constant(tmp_path):
    audit = _air_audit()
    app = tmp_path / "DellToy" / "backend" / "app"
    app.mkdir(parents=True)
    (app / "engine.py").write_text("RHO_AIR = 1.2\n")
    bad = audit.errors(audit.audit(tmp_path))
    assert [(f.component, f.file, f.name) for f in bad] == [("DellToy", "engine.py", "RHO_AIR")]
