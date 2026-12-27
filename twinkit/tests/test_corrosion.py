"""Corrosion life (DCI-288), held to a steam table, to the catalog item's
tables and to the independent implementation in ``tools/corrosion_tables.py``."""

import importlib.util
import math
from pathlib import Path

import pytest

from twinkit import corrosion as co
from twinkit.testing import assert_engine_is_pure

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "corrosion_tables", ROOT / "tools" / "corrosion_tables.py")
tables = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tables)


def test_the_module_is_pure():
    assert_engine_is_pure(co)


# --- Humidity ---------------------------------------------------------------

#: The Lide table's rows as read (kPa), from SOURCES["steam_table"].
STEAM_KPA = {0: 0.6113, 20: 2.3388, 35: 5.6267, 50: 12.344}


@pytest.mark.parametrize("t_c", sorted(STEAM_KPA))
def test_magnus_is_within_three_tenths_of_a_percent_of_the_steam_table(t_c):
    assert co.p_sat_hpa(t_c) / 10.0 == pytest.approx(STEAM_KPA[t_c], rel=0.003)


@pytest.mark.parametrize("t_c,rh,rise", [(30, 80, 0), (30, 80, 10), (-10, 35, 22),
                                          (45, 12, 3.5), (15, 90, 15)])
def test_water_vapour_is_conserved_from_inlet_to_board(t_c, rh, rise):
    board = co.board_rh_pct(t_c, rh, t_c + rise)
    assert co.vapour_pressure_hpa(t_c + rise, board) == pytest.approx(
        co.vapour_pressure_hpa(t_c, rh), rel=1e-12)


def test_a_board_that_is_off_sits_at_the_inlets_humidity():
    assert co.board_rh_pct(30, 80, 30) == pytest.approx(80.0)


def test_board_humidity_falls_with_every_kelvin_of_rise():
    last = 101.0
    for rise in range(0, 31):
        now = co.board_rh_pct(30, 80, 30 + rise)
        assert now < last
        last = now


#: DCI-288's worked table: board humidity at 0, 5, 10 and 15 K of rise.
SPEC_HUMIDITY = {
    (30, 80): (80, 60, 46, 35),
    (35, 60): (60, 46, 35, 27),
    (15, 90): (90, 66, 49, 36),
    (25, 50): (50, 37, 28, 21),
}


@pytest.mark.parametrize("inlet", sorted(SPEC_HUMIDITY))
def test_the_humidity_table_reproduces(inlet):
    got = [co.board_rh_pct(*inlet, inlet[0] + r) for r in (0, 5, 10, 15)]
    for g, want in zip(got, SPEC_HUMIDITY[inlet]):
        # The item prints whole percents. One cell is a point off: 15 °C and
        # 90 % warmed by 10 K is 48.5 %, which the item prints as 49.
        assert g == pytest.approx(want, abs=0.6)
    assert co.board_rh_pct(15, 90, 25) == pytest.approx(48.46, abs=0.01)


def test_the_dew_point_inverts_the_curve():
    for t_c, rh in ((30, 80), (25, 80), (-5, 80), (40, 20)):
        dew = co.dew_point_c(t_c, rh)
        assert dew < t_c
        assert co.p_sat_hpa(dew) == pytest.approx(co.vapour_pressure_hpa(t_c, rh), rel=1e-12)
    assert co.dew_point_c(25, 100) == pytest.approx(25.0)
    assert co.dew_point_c(25, 0) is None
    assert co.dew_point_c(25, 80) == pytest.approx(21.31, abs=0.01)


def test_a_surface_below_the_dew_point_reads_over_a_hundred():
    assert co.board_rh_pct(25, 80, 15) > 100 > co.board_rh_pct(25, 80, 22)


# --- The rate law -----------------------------------------------------------

def test_the_items_relative_rates_reproduce():
    """40.6 off, 12.0 at 5 K, 1.1 at 10 K and 0.55 at 15 K, relative to 25 °C
    and 50 %."""
    base = co.g(25, 50)
    got = [co.g(30 + r, co.board_rh_pct(30, 80, 30 + r)) / base for r in (0, 5, 10, 15)]
    for g, want in zip(got, (40.6, 12.0, 1.1, 0.55)):
        assert g == pytest.approx(want, rel=0.01)


def test_off_against_a_ten_kelvin_rise_is_about_37_times_on_the_items_law():
    ratio = 1.0 / co.rate_ratio(30, 80, 40, co.SPEC_LAW)
    assert ratio == pytest.approx(37, abs=2)
    assert ratio == pytest.approx(36.73, abs=0.01)


def test_silver_depends_less_on_humidity_than_copper():
    """The paper read says so; the size of the difference is an estimate.
    The item's 37 is copper's figure here, and silver's is about 12."""
    assert co.LAWS["copper"] == co.SPEC_LAW
    assert co.LAWS["silver"].n < co.LAWS["copper"].n
    copper = 1.0 / co.rate_ratio(30, 80, 40, co.LAWS["copper"])
    silver = 1.0 / co.rate_ratio(30, 80, 40, co.LAWS["silver"])
    assert silver == pytest.approx(12.13, abs=0.01)
    assert 1 < silver < copper


def test_the_wet_dust_step_sits_at_sixty_percent():
    law = co.SPEC_LAW
    below, above = co.g(25, 50, law), co.g(25, 70, law)
    # The power law alone gives (70/50)^3 = 2.7; the step adds a decade.
    assert above / below > 20
    flat = law._replace(beta=0.0)
    assert co.g(25, 70, flat) / co.g(25, 50, flat) == pytest.approx(1.4 ** 3)


def test_rates_rise_with_temperature_and_humidity():
    for law in co.LAWS.values():
        assert co.g(35, 50, law) > co.g(25, 50, law)
        assert co.g(25, 60, law) > co.g(25, 50, law)
        # Arrhenius, 0.3 eV, 25 to 35 °C.
        assert co.g(35, 50, law) / co.g(25, 50, law) == pytest.approx(
            math.exp(0.3 / co.BOLTZMANN_EV_K * (1 / 298.15 - 1 / 308.15)))


def test_the_duty_cycle_is_a_weighted_mean():
    on = co.rate_ratio(30, 80, 40)
    assert co.duty_ratio(on, 1.0) == on
    assert co.duty_ratio(on, 0.0) == 1.0
    # Off at night: about 19 times faster than always on.
    assert co.duty_ratio(on, 0.5) / on == pytest.approx(18.9, abs=0.1)


# --- Lifetime ---------------------------------------------------------------

def test_the_calibration_point_is_met_exactly():
    for metal, cal in co.CALIBRATIONS.items():
        median = co.median_years(cal.limit_rate, cal)
        assert co.loss_fraction(5.0, median, cal.sigma) == pytest.approx(0.001, rel=1e-9)
    assert co.CALIBRATIONS["silver"].median_at_limit == pytest.approx(59.24, abs=0.01)


#: DCI-288's silver table: rate → (median years, % lost in 5 years, years to 1 %).
SPEC_LIFETIMES = {
    200: (59, 0.10, 9.2),
    1000: (11.8, 14.0, 1.8),
    2000: (5.9, 41.6, 0.9),
    400: (29.6, 1.3, 4.6),
    4000: (3.0, 74.4, 0.5),
}


@pytest.mark.parametrize("rate", sorted(SPEC_LIFETIMES))
def test_the_lifetime_table_reproduces(rate):
    cal = co.CALIBRATIONS["silver"]
    median = co.median_years(rate, cal)
    got = (median, 100 * co.loss_fraction(5, median), co.years_to_loss(0.01, median))
    for g, want in zip(got, SPEC_LIFETIMES[rate]):
        # The item prints two or three figures; 0.05 covers its rounding.
        assert g == pytest.approx(want, rel=0.01, abs=0.05)


def test_life_falls_with_rate_and_a_zero_rate_never_fails():
    cal = co.CALIBRATIONS["copper"]
    assert co.median_years(600, cal) == pytest.approx(co.median_years(300, cal) / 2)
    assert math.isinf(co.median_years(0, cal))
    assert co.loss_fraction(5, math.inf) == 0
    assert math.isinf(co.years_to_loss(0.01, math.inf))


def test_the_normal_quantile_inverts_the_cdf():
    for p in (0.001, 0.01, 0.5, 0.9, 0.999):
        assert co.normal_cdf(co.normal_quantile(p)) == pytest.approx(p, rel=1e-9)
    assert co.normal_quantile(0.001) == pytest.approx(-3.0902, abs=1e-4)
    with pytest.raises(ValueError):
        co.normal_quantile(0)


# --- Classes ----------------------------------------------------------------

def test_the_copper_classes_are_the_ones_read():
    """ASHRAE's Table 2: G1 below 300, G2 300 to 1000, G3 1000 to 2000, GX
    above 2000 Å per month."""
    assert co.COPPER_CLASS_LIMITS == (300.0, 1000.0, 2000.0)
    for rate, want in ((0, "G1"), (299, "G1"), (300, "G2"), (999, "G2"),
                       (1000, "G3"), (1999, "G3"), (2000, "GX"), (9000, "GX")):
        assert co.metal_class(rate, co.COPPER_CLASS_LIMITS) == want


def test_silver_is_held_to_200_and_the_worse_coupon_sets_the_class():
    assert co.SILVER_CLASS_LIMITS[0] == 200.0
    assert co.isa_class(250, 150) == "G1"
    assert co.isa_class(250, 200) == "G2"      # silver alone leaves G1
    assert co.isa_class(1200, 150) == "G3"
    assert co.isa_class(100, 2500) == "GX"


# --- Sensitivities ----------------------------------------------------------

def test_sensitivities_are_log_derivatives():
    # result = n^2 has d ln / d ln n = 2 and no dependence on the rest.
    s = co.sensitivities(lambda law: law.n ** 2, co.SPEC_LAW)
    assert s["n"] == pytest.approx(2.0, abs=1e-3)
    assert all(abs(v) < 1e-12 for k, v in s.items() if k != "n")


def test_the_off_over_on_ratio_leans_on_the_exponent_and_the_step():
    s = co.sensitivities(lambda law: 1.0 / co.rate_ratio(30, 80, 40, law), co.SPEC_LAW)
    # d ln ratio / d ln n = n ln(h_off / h_on), exactly.
    h_on = co.board_rh_pct(30, 80, 40)
    assert s["n"] == pytest.approx(3 * math.log(80 / h_on), rel=1e-3)
    assert s["beta"] > 0.5 and s["ea_ev"] < 0


# --- The independent implementation -----------------------------------------

def test_the_two_vapour_curves_and_dew_points_agree():
    for t in range(-40, 61, 5):
        assert co.p_sat_hpa(t) == pytest.approx(tables.p_sat(t), rel=1e-12)
    for t, rh in ((30, 80), (25, 80), (-5, 80), (40, 20), (10, 55)):
        assert co.dew_point_c(t, rh) == pytest.approx(tables.dew_point(t, rh), abs=1e-8)
        for rise in (0, 5, 10, 15, 31):
            assert co.board_rh_pct(t, rh, t + rise) == pytest.approx(
                tables.board_rh(t, rh, t + rise), rel=1e-12)


def test_the_two_rate_laws_agree():
    for metal, n in (("copper", tables.N_COPPER), ("silver", tables.N_SILVER)):
        for t in (-10, 15, 25, 30, 46):
            for rh in (5, 35, 50, 59, 60, 61, 80, 100):
                assert co.g(t, rh, co.LAWS[metal]) == pytest.approx(
                    tables.g(t, rh, n=n), rel=1e-10)
        for rise in (5, 10, 15):
            assert 1.0 / co.rate_ratio(30, 80, 30 + rise, co.LAWS[metal]) == pytest.approx(
                tables.off_over_on(30, 80, rise, n=n), rel=1e-10)


def test_the_two_lifetime_tables_agree():
    for metal in ("copper", "silver"):
        cal = co.CALIBRATIONS[metal]
        assert cal.median_at_limit == pytest.approx(tables.median_at_limit(), rel=1e-9)
        for rate in (50, 200, 400, 1000, 2000, 4000):
            median = co.median_years(rate, cal)
            theirs = tables.life(rate, metal)
            assert median == pytest.approx(theirs[0], rel=1e-9)
            assert 100 * co.loss_fraction(5, median) == pytest.approx(theirs[1], rel=1e-7)
            assert co.years_to_loss(0.01, median) == pytest.approx(theirs[2], rel=1e-9)
    assert co.duty_ratio(0.2, 0.3) == pytest.approx(tables.duty(0.2, 0.3))
