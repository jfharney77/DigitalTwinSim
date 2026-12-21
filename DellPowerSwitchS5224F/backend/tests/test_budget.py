"""The S5224F-ON's budget arithmetic, pinned (DCI-392). Every figure the
twin shows comes from ``app.budget``; these are the spec's numbers checked
against first principles, not against the module's own output."""

from __future__ import annotations

import pytest

import app.budget as budget
from app.budget import (
    BUFFER_MB,
    BUILD_BY_ID,
    BUILDS,
    DEFAULT_BUILD,
    FORWARDING_FIGURES,
    MAX_WATTS,
    PUBLISHED_CAPACITY_GBPS,
    TYPICAL_WATTS,
    buffer_per_port_mb,
    buffer_per_port_ms,
    build_budget,
    burst_fill_us,
    line_rate_mpps,
    oversub,
    port_sum_gbps,
    power_band,
    reload_budget,
)
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(budget)


def test_the_faceplate_sums():
    b = oversub()
    assert (b.down_gbps, b.up_gbps, b.ratio) == (600, 400, 1.5)
    assert port_sum_gbps() == 24 * 25 + 4 * 100 == 1_000


@pytest.mark.parametrize(
    "build_id, servers, down, up, ratio",
    [
        ("one-switch", 24, 600, 400, 1.5),
        ("vlt-pair-100g", 24, 600, 200, 3.0),
        ("vlt-pair-100g-one-link", 24, 600, 300, 2.0),
        ("vlt-pair-25g", 22, 550, 400, 1.375),
    ],
)
def test_each_build(build_id, servers, down, up, ratio):
    b = build_budget(BUILD_BY_ID[build_id])
    assert (b.servers, b.down_gbps, b.up_gbps, b.ratio) == (servers, down, up, ratio)
    assert b.ratio == b.down_gbps / b.up_gbps


def test_the_default_build_is_the_two_port_pair_link():
    assert DEFAULT_BUILD.id == "vlt-pair-100g"
    assert (DEFAULT_BUILD.vlti_on, DEFAULT_BUILD.vlti_ports) == ("100g", 2)
    assert len({b.id for b in BUILDS}) == len(BUILDS) == 4


def test_a_reload_does_not_give_the_uplink_back():
    """The survivor's pair-link ports stay configured for a peer."""
    r = reload_budget(DEFAULT_BUILD)
    assert (r.down_gbps, r.up_gbps, r.ratio) == (600, 200, 3.0)


def test_each_pair_link_port_is_a_quarter_of_the_way_out():
    ups = [oversub(vlti_ports=k, vlti_on="100g").up_gbps for k in range(4)]
    assert ups == [400, 300, 200, 100]
    with pytest.raises(AssertionError):
        oversub(vlti_ports=4, vlti_on="100g")


def test_vlti_on_server_ports_costs_servers_not_uplink():
    b = oversub(vlti_ports=2, vlti_on="25g")
    assert (b.servers, b.up_gbps, b.vlti_gbps) == (22, 400, 50)
    # A rack with fewer servers than free ports loses none.
    assert oversub(servers=20, vlti_ports=2, vlti_on="25g").servers == 20
    assert oversub(vlti_ports=2, vlti_on="none") == oversub()


def test_buffer_share_and_drain_time():
    assert buffer_per_port_mb() == pytest.approx(32 / 24)
    assert round(buffer_per_port_mb(), 2) == 1.33
    # 1.333 MB x 8 bits / 25 Gb/s, decimal megabytes.
    assert buffer_per_port_ms() == pytest.approx(32e6 / 24 * 8 / 25e9 * 1e3)
    assert round(buffer_per_port_ms(), 2) == 0.43
    # Four uplinks (400 Gb/s) into one 25 GbE port: net fill 375 Gb/s.
    assert burst_fill_us(400) == pytest.approx(32e6 / 24 * 8 / 375e9 * 1e6)
    assert round(burst_fill_us(400)) == 28
    with pytest.raises(AssertionError):
        burst_fill_us(25)


def test_power_band_is_the_sheets_and_is_self_consistent():
    band = power_band()
    assert (band.typical_watts, band.max_watts) == (TYPICAL_WATTS, MAX_WATTS) == (200, 455)
    assert band.headroom_watts == 255
    assert (band.amps_110v, band.amps_220v, band.btu_per_hour) == (4.2, 2.1, 1_552)
    # 455 W x 3.412142 BTU/h per W = 1,552.5: the sheet's 1,552 to within one.
    assert band.computed_btu_per_hour == pytest.approx(455 * 3.412142)
    assert round(band.computed_btu_per_hour, 1) == 1_552.5
    assert abs(band.computed_btu_per_hour - band.btu_per_hour) < 1
    # The sheet's currents are a little above W / V; the twin shows both.
    assert round(band.computed_amps_110v, 2) == 4.14 < band.amps_110v
    assert round(band.computed_amps_220v, 2) == 2.07 < band.amps_220v


def test_three_forwarding_figures_are_carried_and_none_is_chosen():
    assert [f.mpps for f in FORWARDING_FIGURES] == [720, 954, 1_420]
    assert len({f.source for f in FORWARDING_FIGURES}) == 3
    assert all(f.read for f in FORWARDING_FIGURES)
    # No function in the module returns "the" forwarding rate.
    assert not [n for n in dir(budget) if "forwarding_rate" in n.lower()]
    # The twin's own arithmetic matches none of them.
    line = line_rate_mpps(port_sum_gbps())
    assert round(line) == 1_488
    assert all(abs(line - f.mpps) > 50 for f in FORWARDING_FIGURES)


def test_published_capacity_is_not_a_port_sum():
    assert PUBLISHED_CAPACITY_GBPS == 1_080
    assert PUBLISHED_CAPACITY_GBPS not in (port_sum_gbps(), 2 * port_sum_gbps())
    assert BUFFER_MB == 32
