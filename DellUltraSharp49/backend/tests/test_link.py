"""The lane arithmetic (DCI-362), against figures worked by hand.

The expected numbers below are typed in, not computed with ``app.link``:
5,200 x 1,481 x 60 = 462,072,000; 469.00 MHz x 24 = 11.256 Gb/s; and so on.
"""

from __future__ import annotations

import pytest

from app import link


def test_cvt_rb2_clock_is_dci_362s_462_1_mhz():
    # line time (16,666.67 - 460) / 1440 = 11.2546 us; 460 / 11.2546 = 40.87,
    # so 41 blank lines and a 1,481-line frame of 5,200 pixels.
    assert link.cvt_rb2(5120, 1440, 60) == pytest.approx(462.072, abs=1e-6)
    assert round(link.cvt_rb2(5120, 1440, 60), 1) == 462.1


def test_stream_rates_under_the_estimated_clock_match_the_spec():
    clock = link.cvt_rb2(5120, 1440, 60)
    assert round(link.stream_gbps(clock, 24), 2) == 11.09
    assert round(link.stream_gbps(clock, 30), 2) == 13.86


def test_stream_rates_under_the_guides_clock():
    assert round(link.stream_gbps(469.0, 24), 2) == 11.26
    assert round(link.stream_gbps(469.0, 30), 2) == 14.07
    assert round(link.stream_gbps(231.25, 24), 2) == 5.55


@pytest.mark.parametrize("lanes, rate, gbps", [
    (4, "HBR3", 25.92), (2, "HBR3", 12.96), (4, "HBR2", 17.28), (2, "HBR2", 8.64), (1, "HBR3", 6.48),
])
def test_dp_capacity(lanes, rate, gbps):
    assert link.dp_capacity_gbps(lanes, rate) == gbps


def test_dp_capacity_refuses_what_displayport_does_not_do():
    with pytest.raises(ValueError):
        link.dp_capacity_gbps(3)
    with pytest.raises(ValueError):
        link.dp_capacity_gbps(4, "HBR4")
    with pytest.raises(ValueError):
        link.usb_usable_gbps("usb4")


def test_usb_figures_and_which_one_is_an_estimate():
    assert link.usb_usable_gbps("usb2") == link.USB2_PRACTICAL_GBPS == 0.3
    assert link.USB2_PRACTICAL_GBPS < link.USB2_SIGNALLING_GBPS == 0.48
    assert link.usb_usable_gbps("usb3") == 9.7
    assert link.usb_usable_gbps("none") == 0.0
    assert link.ethernet_usable_gbps(2.5, "usb3") == 2.5
    assert link.ethernet_usable_gbps(2.5, "usb2") == 0.3


def test_the_pairs_are_always_four():
    assert link.pairs("high_resolution") == ["dp"] * 4
    assert link.pairs("high_data_speed") == ["dp", "dp", "usb3", "usb3"]


def test_the_specs_two_rows_under_the_estimated_clock():
    """DCI-362's table: four lanes 53.5% / 42.8%, two lanes 107% / 85.6%."""
    video_first, high_data = link.prioritization_table(link.cvt_rb2(5120, 1440, 60))
    assert (video_first["dp_lanes"], video_first["dp_gbps"], video_first["usb"]) == (4, 25.92, "usb2")
    assert round(100 * video_first["share_10"], 1) == 53.5
    assert round(100 * video_first["share_8"], 1) == 42.8
    assert video_first["ethernet_gbps"] == 0.3
    assert (high_data["dp_lanes"], high_data["dp_gbps"], high_data["usb"]) == (2, 12.96, "usb3")
    assert round(100 * high_data["share_10"], 1) == 107.0
    assert round(100 * high_data["share_8"], 1) == 85.6
    assert high_data["ethernet_gbps"] == 2.5


def test_ten_bits_fit_four_hbr3_lanes_and_not_two_under_either_clock():
    for clock in (469.0, link.cvt_rb2(5120, 1440, 60)):
        four, two = link.prioritization_table(clock)
        assert four["fits_10"] and four["fits_8"]
        assert two["fits_8"] and not two["fits_10"]


def test_usb_2_costs_the_network_port_88_percent():
    assert round(100 * (1 - link.ethernet_usable_gbps(2.5, "usb2") / 2.5)) == 88
