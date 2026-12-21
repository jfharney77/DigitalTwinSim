"""The trace's claims: what arrives is Dell's guide, the rest is arithmetic."""

from __future__ import annotations

import pytest

from app import catalog, engine, link
from app.anatomy import ANATOMY
from app.catalog import DSC_STATED, FACTS
from app.engine import MAX_W, clock_table, given_up, guide_mode, settings_table, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["standby", "plug", "high_data", "ten_bit_ask", "high_resolution", "older_laptop",
          "older_high_resolution", "second_cable"]
TRACE = simulate()
BY = {s.phase: s for s in TRACE}


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)
    for module in (engine, link, catalog):
        assert_engine_is_pure(module)


def test_the_guides_table_is_what_arrives():
    """Dell's Video Bandwidth table, p. 31: (refresh, bits) per cabling."""
    assert guide_mode("dp14", "usbc", "high_data_speed") == (60, 8)
    assert guide_mode("dp14", "usbc", "high_resolution") == (60, 8)
    assert guide_mode("dp12", "usbc", "high_data_speed") == (30, 8)
    assert guide_mode("dp12", "usbc", "high_resolution") == (60, 8)
    assert guide_mode("dp12", "dp+data", "none") == (60, 10)
    for s in TRACE:
        if s.refresh_hz:
            assert (s.refresh_hz, s.colour_bits) == guide_mode(s.host, s.cabling, s.prioritization)


def test_the_arithmetic_never_contradicts_the_guide():
    """Every mode the guide lists fits the lanes the setting gives it, and the
    one mode it lists at 30 Hz is the one where 60 Hz does not fit."""
    for row in settings_table():
        assert row.share_listed <= 1, row.id
        assert (row.guide_refresh_hz == 60) == row.fits_8, row.id


def test_high_data_speed_on_displayport_1_4():
    s = BY["high_data"]
    assert (s.dp_lanes, s.lane_rate, s.dp_gbps) == (2, "HBR3", 12.96)
    assert s.pairs == ["dp", "dp", "usb3", "usb3"]
    assert (s.refresh_hz, s.colour_bits, s.gbps_delivered) == (60, 8, 11.26)
    assert s.dp_lane_share == pytest.approx(0.869, abs=0.0005)
    assert (s.usb_mode, s.ethernet_usable_gbps, s.ethernet_is_estimate) == ("usb3", 2.5, False)
    assert s.given_up == ["10-bit colour"] and s.cable_trade_offs == 1


def test_ten_bits_do_not_fit_two_hbr3_lanes_and_are_not_delivered():
    s = BY["ten_bit_ask"]
    assert not DSC_STATED
    assert (s.requested_bits, s.gbps_needed) == (10, 14.07)
    assert s.share_needed == pytest.approx(1.086, abs=0.0005) and s.share_needed > 1
    assert s.colour_bits == 8 and not s.ten_bits_would_fit
    assert s.gbps_delivered <= s.dp_gbps


def test_high_resolution_gives_all_four_pairs_to_the_picture():
    s = BY["high_resolution"]
    assert (s.dp_lanes, s.dp_gbps, s.pairs) == (4, 25.92, ["dp"] * 4)
    assert (s.usb_mode, s.ethernet_usable_gbps, s.ethernet_is_estimate) == ("usb2", 0.3, True)
    # Arithmetic says 10 bits would fit (54.3%); the guide lists 8, and the twin follows the guide.
    assert s.ten_bits_would_fit and s.share_needed == pytest.approx(0.543, abs=0.0005)
    assert s.colour_bits == 8
    assert s.given_up == ["10-bit colour", "USB 3 hub"]


def test_the_displayport_1_2_laptop_gets_60_hz_or_a_fast_hub_not_both():
    slow, wide = BY["older_laptop"], BY["older_high_resolution"]
    assert (slow.dp_gbps, slow.refresh_hz, slow.usb_mode) == (8.64, 30, "usb3")
    assert slow.share_needed == pytest.approx(1.303, abs=0.0005)
    assert slow.gbps_delivered == 5.55 and slow.dp_lane_share == pytest.approx(0.642, abs=0.0005)
    assert (wide.dp_gbps, wide.refresh_hz, wide.usb_mode) == (17.28, 60, "usb2")
    assert wide.dp_lane_share == pytest.approx(0.651, abs=0.0005)
    assert "60 Hz" in slow.given_up and "USB 3 hub" not in slow.given_up
    assert "USB 3 hub" in wide.given_up and "60 Hz" not in wide.given_up
    one_cable = [s for s in TRACE if s.host == "dp12" and s.cabling == "usbc"]
    assert all(s.refresh_hz < 60 or s.usb_mode != "usb3" for s in one_cable)


def test_no_trade_offs_only_with_the_data_only_port_in_use():
    """DCI-362's acceptance criterion, on the count as this twin defines it."""
    with_picture = [s for s in TRACE if s.refresh_hz]
    assert with_picture
    for s in with_picture:
        assert (s.cable_trade_offs == 0) == (s.cabling == "dp+data"), s.phase
        assert s.cable_trade_offs == len(s.given_up) == len(given_up(s.refresh_hz, s.colour_bits, s.usb_mode))
    last = TRACE[-1]
    assert last.cable_trade_offs == 0 and last.cabling == "dp+data" and last.cables == 2
    assert "data-in" in last.active_regions and "cable-data" in last.active_regions
    assert (last.refresh_hz, last.colour_bits, last.usb_mode) == (60, 10, "usb3")
    assert last.dp_lane_share == pytest.approx(0.814, abs=0.0005)
    assert all(s.cable_trade_offs >= 1 for s in with_picture if s.cabling == "usbc")


def test_charging_is_listed_only_on_the_one_cable():
    assert all(s.laptop_charge_watts == 90 for s in TRACE if s.cabling == "usbc")
    assert TRACE[-1].laptop_charge_watts == 0


def test_the_pairs_and_the_lit_regions_agree():
    for s in TRACE:
        assert len(s.pairs) == 4
        assert s.pairs.count("dp") == (s.dp_lanes if s.cabling == "usbc" else 0)
        if s.cabling != "usbc":
            assert not {"pair-1", "pair-2", "pair-3", "pair-4", "usbc-in"} & set(s.active_regions)
        if s.dp_lanes and s.cabling == "usbc":
            assert {"pair-1", "pair-2", "pair-3", "pair-4"} <= set(s.active_regions)


def test_nothing_delivered_exceeds_the_lanes():
    for s in TRACE:
        if s.dp_gbps:
            assert s.gbps_delivered <= s.dp_gbps
        assert s.ethernet_usable_gbps <= FACTS["ethernet_gbps"].value


def test_the_settings_table():
    rows = {r.id: r for r in settings_table()}
    assert set(rows) == {"dp14-high_resolution", "dp14-high_data_speed",
                         "dp12-high_resolution", "dp12-high_data_speed"}
    assert [rows[i].cable_trade_offs for i in sorted(rows)] == [2, 2, 1, 2]
    assert rows["dp14-high_data_speed"].fits_8 and not rows["dp14-high_data_speed"].fits_10
    assert rows["dp14-high_resolution"].fits_10
    assert not rows["dp12-high_data_speed"].fits_8
    assert all(r.ethernet_is_estimate == (r.ethernet_gbps == 0.3) for r in rows.values())


def test_the_conclusion_is_the_same_under_both_pixel_clocks():
    guide, rb2 = clock_table()
    assert (guide.clock_mhz, guide.gbps_8, guide.gbps_10) == (469.0, 11.26, 14.07)
    assert (rb2.clock_mhz, rb2.gbps_8, rb2.gbps_10) == (462.07, 11.09, 13.86)
    for row in (guide, rb2):
        assert row.share_8_two_lanes < 1 < row.share_10_two_lanes
        assert row.share_10_four_lanes < 1
    assert (rb2.share_8_two_lanes, rb2.share_10_two_lanes, rb2.share_10_four_lanes) == (0.856, 1.07, 0.535)


def test_the_power_ledger_stays_inside_the_maximum():
    assert all(s.wall_watts <= MAX_W for s in TRACE)
    assert TRACE[0].wall_watts == FACTS["standby_watts"].value == 0.3
    assert max(s.wall_watts for s in TRACE) == FACTS["operating_watts"].value == 45.0


def test_every_product_figure_carries_a_source_and_today_as_its_read_date():
    for key, f in FACTS.items():
        assert f.source and f.says and f.url.startswith("https://"), key
        assert f.read == "2026-12-18", key
        assert ("guide" in f.source.lower()) == (f.url == catalog.GUIDE_URL), key
