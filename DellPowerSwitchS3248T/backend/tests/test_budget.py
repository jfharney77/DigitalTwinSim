"""The S3248T-ON's budget: the numbers DCI-262 pins, recomputed from the
constants, and the places Dell's pages disagree."""

from __future__ import annotations

import pytest

import app.budget as budget
from app.budget import (
    BUILD_BY_ID,
    BUILDS,
    COMPARISON_CAPACITY_GBPS,
    COMPARISON_MPPS,
    COPPER_PORTS,
    DEFAULT_BUILD,
    DEFAULT_RACK,
    FABRIC_GBPS,
    FORWARD_MPPS,
    FORWARDING_FIGURES,
    MAX_BTU_PER_HOUR,
    MAX_WATTS,
    PSU_WATTS,
    RackMgmt,
    btu_from_watts,
    downlink_gbps,
    endpoints,
    frame_bytes_at,
    line_rate_mpps,
    min_frame_mpps,
    oversubscription,
    port_sum_gbps,
    ports_spare,
    ports_used,
    psu_load,
    racks_per_switch,
    uplink_gbps,
    watts_from_btu,
)
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(budget)


def test_the_port_sum_is_half_dells_fabric_figure_exactly():
    assert port_sum_gbps() == 48 * 1 + 4 * 10 + 2 * 100 == 288
    assert 2 * port_sum_gbps() == FABRIC_GBPS == 576
    # Dell's comparison page prints the one-way figure.
    assert COMPARISON_CAPACITY_GBPS == port_sum_gbps()


def test_minimum_frames_at_the_port_sum_are_under_the_product_pages_rate():
    assert min_frame_mpps() == pytest.approx(288e9 / (84 * 8) / 1e6)
    assert round(min_frame_mpps(), 1) == 428.6
    assert min_frame_mpps() < FORWARD_MPPS == 800


def test_the_comparison_pages_rate_is_under_line_rate_at_64_bytes():
    """Found while building: Dell's comparison page prints 400 Mpps, which
    is below the 428.6 Mpps the port sum needs at 64-byte frames. It is line
    rate only from 70-byte frames up. The twin carries both of Dell's
    figures and picks neither."""
    assert COMPARISON_MPPS == 400 < min_frame_mpps()
    assert FORWARD_MPPS == 2 * COMPARISON_MPPS
    assert frame_bytes_at(COMPARISON_MPPS) == pytest.approx(70.0)
    assert line_rate_mpps(port_sum_gbps(), 70) == pytest.approx(400.0)
    assert [f.mpps for f in FORWARDING_FIGURES] == [800, 400]
    assert all("read 2026-12-19" in f.source for f in FORWARDING_FIGURES)


def test_the_copper_side_is_undersubscribed_four_to_one():
    assert (downlink_gbps(), uplink_gbps()) == (48, 200)
    assert oversubscription() == 0.24
    assert uplink_gbps() / downlink_gbps() == pytest.approx(4.17, abs=0.01)
    # One uplink alone still exceeds every copper port together.
    assert uplink_gbps(1) > downlink_gbps()


def test_one_supply_carries_the_maximum_at_thirty_eight_and_a_half_percent():
    assert (MAX_WATTS, PSU_WATTS) == (212, 550)
    assert round(psu_load(1), 3) == 0.385
    assert round(100 * psu_load(1), 1) == 38.5
    assert round(100 * psu_load(2), 1) == 19.3
    assert psu_load(0) == 0.0
    assert psu_load(1) < 1


def test_the_thermal_figure_and_the_watts_do_not_agree():
    """Dell's page: 212 W maximum and 349.06 BTU/hr maximum. 212 W is 723
    BTU/hr; 349.06 BTU/hr is 102 W. Both are carried."""
    assert MAX_BTU_PER_HOUR == 349.06
    assert round(btu_from_watts(), 1) == 723.4
    assert round(watts_from_btu(), 1) == 102.3
    assert btu_from_watts() / MAX_BTU_PER_HOUR == pytest.approx(2.07, abs=0.01)


def test_the_illustrative_rack_is_thirteen_ports_and_three_racks():
    assert DEFAULT_RACK == RackMgmt(8, False, 2, 2, 1)
    assert endpoints() == 13
    assert racks_per_switch() == 3
    assert (ports_used(), ports_spare()) == (39, 9)


def test_a_second_bmc_port_makes_it_twenty_one_and_two_racks():
    rack = DEFAULT_RACK._replace(second_bmc=True)
    assert endpoints(rack) == 21
    assert racks_per_switch(rack) == 2
    assert (ports_used(rack), ports_spare(rack)) == (42, 6)
    assert BUILD_BY_ID["second-bmc-port"].rack == rack


def test_ports_bind_before_bandwidth_for_any_rack():
    """However a rack is filled, the copper it can offer never reaches the
    uplinks: the port count is always the first limit."""
    for servers in range(1, 25):
        for two in (False, True):
            rack = RackMgmt(servers=servers, second_bmc=two)
            used = ports_used(rack)
            assert 0 <= used <= COPPER_PORTS
            assert used + ports_spare(rack) == COPPER_PORTS
            assert used * 1 < uplink_gbps()
            assert ports_spare(rack) < endpoints(rack) or racks_per_switch(rack) == 0


def test_the_default_build_is_one_port_per_server():
    assert DEFAULT_BUILD.id == "one-port-per-server"
    assert [b.id for b in BUILDS] == ["one-port-per-server", "second-bmc-port"]


def test_every_dell_constant_names_where_it_was_read():
    import inspect

    src = inspect.getsource(budget)
    for name in ("COPPER_PORTS", "FIBRE_PORTS", "UPLINK_PORTS", "FABRIC_GBPS", "FORWARD_MPPS",
                 "COMPARISON_CAPACITY_GBPS", "BUFFER_MB", "MAX_WATTS", "MAX_BTU_PER_HOUR",
                 "PSU_WATTS"):
        at = src.index(f"\n{name} = ")
        comment = src[src.rfind("#:", 0, at):at]
        assert "read 2026-12-19" in comment, name
