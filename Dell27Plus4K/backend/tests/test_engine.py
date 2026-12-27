"""The link arithmetic (DCI-227's table) and the trace's claims."""

from __future__ import annotations

import pytest

from app import catalog, engine, linkfit
from app.anatomy import ANATOMY
from app.catalog import FACTS
from app.engine import (
    DP_4K120_CLOCK_MHZ,
    DSC_STATED,
    MAX_W,
    frl_table,
    max_clock_8bit_mhz,
    mode_table,
    simulate,
    timing_table,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["unplugged", "hotplug", "edid", "train", "request", "refuse", "eight_bit",
          "sixty_hz", "hdmi_plug", "hdmi_rate"]
TRACE = simulate()


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)
    for module in (engine, linkfit, catalog):
        assert_engine_is_pure(module)


@pytest.mark.parametrize("mid, active, blanked, share", [
    ("60-8", 11.94, 12.54, 0.484),
    ("60-10", 14.93, 15.68, 0.605),
    ("120-8", 23.89, 25.82, 0.996),
    ("120-10", 29.86, 32.27, 1.245),
    ("120-10-422", 19.91, 21.52, 0.830),
])
def test_the_five_rows(mid, active, blanked, share):
    row = {r.id: r for r in mode_table()}[mid]
    assert (row.active_gbps, row.gbps) == (active, blanked)
    assert row.share_of_dp14 == pytest.approx(share, abs=0.001)
    assert row.fits == (share <= 1)


def test_the_cta861_row_does_not_fit_even_at_8_bits():
    clock = linkfit.pixel_clock_mhz(3840, 2160, 120, "cta861")
    assert clock == 1188.0
    assert round(linkfit.stream_gbps(clock, 8), 2) == 28.51
    assert not {r.id: r for r in timing_table()}["cta"].fits


def test_the_8_bit_fit_hangs_on_the_unpublished_timing():
    assert round(DP_4K120_CLOCK_MHZ, 1) == 1075.8
    assert max_clock_8bit_mhz() == 1080.0
    fits = {r.id: r.fits for r in timing_table()}
    assert fits == {"rb2": True, "sibling": False, "cta": False}


def test_fits_names_the_first_fallback_that_fits():
    r = linkfit.fits(3840, 2160, 120, 10, timing="cvt_rb2")
    assert not r["fits"] and r["fallback"]["label"] == "8 bits"
    r = linkfit.fits(3840, 2160, 120, 10, timing="cta861")
    assert r["fallback"]["label"] == "60 Hz"
    with pytest.raises(ValueError):
        linkfit.link_gbps("hdmi21")


def test_hdmi_payloads_and_the_frl_table():
    assert [r.payload_gbps for r in frl_table()] == [21.33, 28.44, 35.56, 42.67]
    assert [(r.fits_8, r.fits_10) for r in frl_table()] == [
        (False, False), (False, False), (True, False), (True, True)
    ]


def test_ten_bits_at_120_hz_is_never_delivered_on_displayport():
    """Unless the guide comes to state DSC, when a DSC step replaces the
    fallback and this test changes with it."""
    assert not DSC_STATED
    for s in TRACE:
        if s.input == "displayport":
            assert not (s.refresh_hz_delivered == 120 and s.colour_depth_bits_delivered >= 10)


def test_nothing_delivered_exceeds_the_link():
    for s in TRACE:
        if s.link_gbps:
            assert s.gbps_delivered <= s.link_gbps
    refused = next(s for s in TRACE if s.phase == "refuse")
    assert refused.share_of_link == pytest.approx(1.245, abs=0.001)
    assert refused.refresh_hz_delivered == refused.colour_depth_bits_delivered == 0


def test_the_two_fallbacks():
    by = {s.phase: s for s in TRACE}
    assert (by["eight_bit"].refresh_hz_delivered, by["eight_bit"].colour_depth_bits_delivered) == (120, 8)
    assert by["eight_bit"].gbps_delivered == 25.82
    assert (by["sixty_hz"].refresh_hz_delivered, by["sixty_hz"].colour_depth_bits_delivered) == (60, 10)
    assert by["sixty_hz"].gbps_delivered == 16.0


def test_hdmi_depth_is_left_open():
    last = TRACE[-1]
    assert last.refresh_hz_delivered == 120
    assert not last.depth_established and last.colour_depth_bits_delivered == 0
    assert last.link_gbps == 0


def test_the_power_ledger_stays_inside_the_maximum():
    assert all(s.wall_watts <= MAX_W for s in TRACE)
    assert TRACE[0].wall_watts == FACTS["standby_watts"].value
    assert max(s.wall_watts for s in TRACE) == FACTS["operating_watts"].value


def test_every_product_figure_carries_a_source_and_a_read_date():
    for key, f in FACTS.items():
        assert f.source and f.says, key
        assert f.read in ("2026-12-11", "2026-12-12"), key
        assert ("guide" in f.source) == bool(f.url), key
