"""The Z9432F-ON's budgets, pinned: the port check, the ceilings, the
forwarding arithmetic, supplies and fans."""

from __future__ import annotations

import pytest

import app.budget as budget
from app.budget import (
    ALL_PORT_WATTS,
    BUILD_BY_ID,
    BUILDS,
    DEFAULT_BUILD,
    FIFTH,
    FITS,
    FITS_HIGH,
    HIGH_LINE,
    LOW_LINE,
    NORMAL,
    OVER_20,
    REJECTED,
    REVERSE,
    REVERSE_HIGH,
    TO_CONFIRM,
    all_ports_at_15_watts,
    amps_at,
    box_line_rate_bpps,
    buffer_per_port_mb,
    buffer_per_port_us,
    chassis_peak_estimate_watts,
    check_ports,
    cooling_within_rating,
    high_power_allowed,
    high_power_used,
    line_rate_floor_bytes,
    line_rate_mpps,
    max_btu_per_hour,
    optics_ceiling_watts,
    optics_share_of_max,
    optics_watts,
    over_budget,
    port_map,
    port_sum_gbps,
    pps_per_port_mpps,
    supplies_redundant,
    survives_one_supply_loss,
    to_confirm,
)
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(budget)


# --- the two ceiling cases ----------------------------------------------------


def test_thirty_two_ports_at_fifteen_watts_is_480():
    assert all_ports_at_15_watts() == 32 * 15 == 480
    assert optics_watts(check_ports(port_map(0), NORMAL)) == 480


def test_four_twenty_watt_ports_make_500():
    assert optics_ceiling_watts(NORMAL) == 4 * 20 + 28 * 15 == 500
    checks = check_ports(port_map(4), NORMAL)
    assert optics_watts(checks) == 500 and over_budget(checks) == 0
    assert high_power_used(checks) == 4


def test_reverse_airflow_has_no_high_power_port_and_480_is_its_upper_bound():
    assert high_power_allowed(REVERSE) == 0 and high_power_allowed(NORMAL) == 4
    assert optics_ceiling_watts(REVERSE) == 480


def test_optics_are_about_a_third_of_the_maximum():
    assert optics_share_of_max(500) == pytest.approx(0.3561, abs=1e-4)
    assert optics_share_of_max(480) == pytest.approx(0.3419, abs=1e-4)


def test_the_chassis_estimate_is_the_maximum_less_the_assumed_optics():
    assert chassis_peak_estimate_watts(480) == 924
    assert chassis_peak_estimate_watts(500) == 904


# --- the port check -----------------------------------------------------------


def test_every_fifteen_watt_optic_fits_on_normal_airflow():
    checks = check_ports(port_map(0), NORMAL)
    assert {c.verdict for c in checks} == {FITS}
    assert all(c.ceiling == ALL_PORT_WATTS for c in checks)


def test_a_fifth_twenty_watt_optic_is_rejected_on_normal_airflow():
    checks = check_ports(port_map(5), NORMAL)
    assert [c.verdict for c in checks[:5]] == [FITS_HIGH] * 4 + [REJECTED]
    assert checks[4].reason == FIFTH and checks[4].port == 5
    assert over_budget(checks) == 1
    assert optics_watts(checks) == 4 * 20 + 27 * 15 == 485


@pytest.mark.parametrize("n", range(1, 33))
def test_never_more_than_four_high_power_ports(n):
    checks = check_ports(port_map(n), NORMAL)
    assert high_power_used(checks) == min(n, 4)
    assert over_budget(checks) == max(n - 4, 0)


@pytest.mark.parametrize("n", range(1, 33))
def test_every_high_power_optic_is_rejected_on_reverse_airflow(n):
    checks = check_ports(port_map(n), REVERSE)
    assert over_budget(checks) == n
    assert all(c.reason == REVERSE_HIGH for c in checks if c.verdict == REJECTED)
    assert high_power_used(checks) == 0


def test_any_four_ports_may_be_the_high_power_ones():
    """Dell's sheet (as quoted) does not say which four, so the check does
    not care where they sit."""
    watts = [15] * 32
    for port in (3, 10, 17, 32):
        watts[port - 1] = 20
    checks = check_ports(watts, NORMAL)
    assert over_budget(checks) == 0
    assert [c.port for c in checks if c.verdict == FITS_HIGH] == [3, 10, 17, 32]


def test_over_twenty_watts_fits_nowhere():
    watts = [15] * 32
    watts[0] = 21
    for airflow in (NORMAL, REVERSE):
        first = check_ports(watts, airflow)[0]
        assert first.verdict == REJECTED
    assert check_ports(watts, NORMAL)[0].reason == OVER_20


def test_reverse_airflow_marks_the_rest_to_confirm_and_never_says_fits():
    checks = check_ports(port_map(4), REVERSE)
    assert to_confirm(checks) == 28
    assert FITS not in {c.verdict for c in checks}
    assert optics_watts(checks) == 28 * 15 == 420


def test_an_empty_cage_asks_for_nothing():
    watts = [0] * 32
    checks = check_ports(watts, NORMAL)
    assert optics_watts(checks) == 0 and over_budget(checks) == 0


def test_the_check_needs_all_32_ports():
    with pytest.raises(AssertionError):
        check_ports([15] * 31, NORMAL)


# --- forwarding ---------------------------------------------------------------


def test_the_port_sum_is_dells_switch_capacity():
    assert port_sum_gbps() == 12_800 == budget.PUBLISHED_CAPACITY_GBPS


def test_5_2_bpps_over_32_ports_is_162_5_mpps():
    assert pps_per_port_mpps(1) == pytest.approx(162.5)
    assert pps_per_port_mpps(2) == pytest.approx(81.25)


def test_the_line_rate_floor_is_about_288_bytes():
    floor = line_rate_floor_bytes(1)
    assert floor == pytest.approx(287.69, abs=0.01)
    assert round(floor) == 288
    # At the floor, line rate is exactly the port's share.
    assert line_rate_mpps(400, floor) == pytest.approx(162.5)
    # Just below it the port needs more than its share; above, less.
    assert line_rate_mpps(400, 256) > 162.5 > line_rate_mpps(400, 512)


def test_counting_both_directions_moves_the_floor_to_about_595_bytes():
    assert line_rate_floor_bytes(2) == pytest.approx(595.38, abs=0.01)


def test_minimum_frames_need_595_mpps_a_port_and_19_bpps_a_box():
    assert line_rate_mpps(400) == pytest.approx(595.24, abs=0.01)
    assert box_line_rate_bpps() == pytest.approx(19.05, abs=0.005)


def test_buffer_share():
    assert buffer_per_port_mb() == 4.125
    assert buffer_per_port_us() == pytest.approx(82.5)


# --- supplies and fans --------------------------------------------------------


def test_low_line_is_non_redundant_and_high_line_is_one_plus_one():
    assert supplies_redundant(HIGH_LINE) and not supplies_redundant(LOW_LINE)
    assert survives_one_supply_loss(HIGH_LINE) and not survives_one_supply_loss(LOW_LINE)


def test_six_of_seven_fans_is_inside_the_rating_and_five_is_not():
    assert cooling_within_rating(7) and cooling_within_rating(6)
    assert not cooling_within_rating(5)


def test_power_arithmetic():
    assert max_btu_per_hour() == pytest.approx(4790.6, abs=0.1)
    assert amps_at(200) == pytest.approx(7.02) and amps_at(100) == pytest.approx(14.04)
    assert budget.MAX_WATTS - budget.TYPICAL_WATTS == 504


# --- the builds ---------------------------------------------------------------


def test_build_ids_and_the_default():
    assert [b.id for b in BUILDS] == [
        "normal-airflow", "reverse-airflow", "fifth-20w-optic", "low-line", "second-fan-fault",
    ]
    assert DEFAULT_BUILD is BUILD_BY_ID["normal-airflow"]
    assert DEFAULT_BUILD.airflow == NORMAL and DEFAULT_BUILD.line == HIGH_LINE
    for b in BUILDS:
        assert len(b.port_watts) == 32


def test_reverse_airflow_is_the_same_port_map_as_the_default():
    assert BUILD_BY_ID["reverse-airflow"].port_watts == DEFAULT_BUILD.port_watts
