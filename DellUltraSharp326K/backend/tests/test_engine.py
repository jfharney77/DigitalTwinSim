"""The link arithmetic, the chair sweep and the trace's claims (DCI-272)."""

from __future__ import annotations

import pytest

from app import catalog, engine
from app.anatomy import ANATOMY
from app.catalog import FACTS, GUIDE_URL, PAGE_URL, READ_ON
from app.engine import (
    DP20_UHBR10,
    DP20_UHBR135,
    MAX_W,
    active_gbps,
    link_table,
    panel_table,
    scaling,
    simulate,
    stream_gbps,
)
from twinkit.displaytiming import DP14_HBR3
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["standby", "link_thunderbolt", "link_mini_dp", "lean_in", "pixels_vanish",
          "arms_length", "desk", "lean_back", "far", "scaling"]
TRACE = simulate()
BY = {s.phase: s for s in TRACE}
LINKS = {r.id: r for r in link_table()}


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)
    for module in (engine, catalog):
        assert_engine_is_pure(module)


def test_the_stream_is_the_guides_pixel_clock():
    assert FACTS["clock_60_mhz"].value == 1378.75 and FACTS["clock_30_mhz"].value == 662.75
    assert stream_gbps(60, 10) == pytest.approx(41.3625)
    assert stream_gbps(60, 8) == pytest.approx(33.09)
    assert stream_gbps(30, 10) == pytest.approx(19.8825)


def test_the_specs_figures_before_blanking_sit_beside_the_real_ones():
    """DCI-272 quoted 30.6 and 38.2 Gb/s, the active pixels alone. With the
    guide's blanking the link carries 33.09 and 41.36."""
    assert round(active_gbps(8), 1) == 30.6 and round(active_gbps(10), 1) == 38.2
    assert stream_gbps(60, 8) > active_gbps(8) and stream_gbps(60, 10) > active_gbps(10)
    # The spec's sentence survives the correction: even the bare pixels at
    # 8 bits exceed DisplayPort 1.4's 25.92 Gb/s.
    assert active_gbps(8) * 1e9 > DP14_HBR3.payload_bps == 25.92e9


def test_the_link_payloads():
    assert DP14_HBR3.payload_bps == pytest.approx(25.92e9)
    assert (DP20_UHBR10.payload_bps, DP20_UHBR135.payload_bps) == (38.69e9, 52.22e9)


@pytest.mark.parametrize("lid, need, link, pct, fits", [
    ("tb-60-10", 41.36, 25.92, 159.6, False),
    ("tb-60-8", 33.09, 25.92, 127.7, False),
    ("usbc-30-10", 19.88, 25.92, 76.7, True),
    ("mdp-60-10", 41.36, 52.22, 79.2, True),
    ("mdp-hbr3-60-10", 41.36, 25.92, 159.6, False),
    ("uhbr10-60-10", 41.36, 38.69, 106.9, False),
])
def test_the_link_rows(lid, need, link, pct, fits):
    row = LINKS[lid]
    assert (row.stream_gbps, row.link_gbps, row.use_pct, row.fits_uncompressed) == (need, link, pct, fits)


def test_the_arithmetic_reproduces_every_row_of_dells_table():
    """Where Dell's guide lists a connection, 'needs DSC for 60 Hz' in the
    guide is 'does not fit uncompressed' here, row for row."""
    listed = [r for r in link_table() if r.guide_needs_dsc is not None]
    assert len(listed) == 4
    for row in listed:
        assert row.guide_says
        if row.refresh_hz == 60:
            assert row.fits_uncompressed is (not row.guide_needs_dsc), row.id
        else:
            # The 30 Hz row is what the guide falls back to without DSC: it must fit.
            assert row.fits_uncompressed and not row.guide_needs_dsc, row.id


def test_thunderbolt_compresses_and_mini_displayport_does_not():
    tb, mdp = BY["link_thunderbolt"], BY["link_mini_dp"]
    assert (tb.compressed_on_this_input, tb.stream_gbps, tb.link_gbps, tb.stream_pct_of_link) == ("yes", 41.36, 25.92, 159.6)
    assert (mdp.compressed_on_this_input, mdp.stream_gbps, mdp.link_gbps, mdp.stream_pct_of_link) == ("no", 41.36, 52.22, 79.2)
    assert BY["standby"].compressed_on_this_input == "n/a" and BY["standby"].link_gbps == 0
    for s in TRACE:
        assert (s.compressed_on_this_input == "yes") == (s.stream_gbps > s.link_gbps > 0)
        assert s.refresh_hz in (0, 60)


def test_resolvable_flips_exactly_once_at_390_mm():
    flags = [s.resolvable_pixels for s in TRACE]
    flips = [i for i in range(1, len(flags)) if flags[i] != flags[i - 1]]
    assert flips == [BY["pixels_vanish"].step]
    assert BY["pixels_vanish"].viewer_distance_mm == 390
    assert BY["lean_in"].resolvable_pixels and not BY["pixels_vanish"].resolvable_pixels
    assert BY["pixels_vanish"].arcmin_per_pixel == pytest.approx(1.0, abs=0.001)
    assert BY["pixels_vanish"].pixels_per_degree == pytest.approx(60.0, abs=0.05)


def test_the_flags_are_the_angles():
    from app import acuity
    from app.catalog import FIFTY_TWO, FOUR_K, THIS

    for s in TRACE:
        assert s.resolvable_pixels == (s.arcmin_per_pixel > 1)
        assert s.resolvable_pixels == (s.pixels_per_degree < 60)
        assert s.resolvable_four_k == (s.ppd_four_k < 60)
        assert s.resolvable_fifty_two == (s.ppd_fifty_two < 60)
        assert s.pixels_per_degree > s.ppd_four_k > s.ppd_fifty_two
        d = s.viewer_distance_mm
        assert s.pixels_per_degree == round(acuity.pixels_per_degree(THIS.pitch_mm, d), 2)
        assert s.ppd_four_k == round(acuity.pixels_per_degree(FOUR_K.pitch_mm, d), 2)
        assert s.ppd_fifty_two == round(acuity.pixels_per_degree(FIFTY_TWO.pitch_mm, d), 2)


def test_the_sweep():
    sweep = [(s.viewer_distance_mm, s.pixels_per_degree, s.ppd_four_k, s.ppd_fifty_two) for s in TRACE[3:9]]
    assert sweep == [
        (300, 46.17, 28.83, 26.65),
        (390, 60.02, 37.48, 34.65),
        (500, 76.95, 48.06, 44.42),
        (635, 97.73, 61.03, 56.42),
        (760, 116.97, 73.05, 67.52),
        (900, 138.52, 86.5, 79.96),
    ]
    # Each panel passes the line once on the way back, in order of pitch.
    assert [s.viewer_distance_mm for s in TRACE[3:9] if not s.resolvable_four_k][0] == 635
    assert [s.viewer_distance_mm for s in TRACE[3:9] if not s.resolvable_fifty_two][0] == 760


def test_at_the_desk_both_32_inch_panels_are_past_the_line():
    s = BY["desk"]
    assert not s.resolvable_pixels and not s.resolvable_four_k and s.resolvable_fifty_two
    assert BY["scaling"].viewer_distance_mm == s.viewer_distance_mm == 635


def test_scaling():
    sc = scaling()
    assert (sc.logical_width, sc.logical_height, sc.physical_per_logical) == (3072, 1728, 4)
    assert (sc.four_k_integer_width, sc.four_k_integer_height) == (1920, 1080)
    assert (sc.four_k_fractional_width, sc.four_k_fractional_height) == (2560, 1440)
    assert sc.workspace_ratio == 1.44 and sc.logical_ppd_desk == 48.9


def test_watts_per_megapixel():
    rows = {r.id: r for r in panel_table()}
    assert rows["u3224kb"].megapixels == 21.23 and rows["u3224kb"].watts_per_megapixel == 2.67
    assert rows["u3225qe"].watts_per_megapixel == 3.68
    assert rows["u5226kw"].watts_per_megapixel == 4.04


def test_the_power_ledger_stays_inside_the_maximum():
    assert all(s.wall_watts <= MAX_W for s in TRACE)
    assert TRACE[0].wall_watts == FACTS["standby_watts"].value == 0.26
    assert max(s.wall_watts for s in TRACE) == FACTS["on_watts"].value == 56.73


def test_the_420_watts_is_shown_both_ways():
    """Dell's page calls 420 W typical; its guide calls it the maximum with
    every USB port loaded. Both are kept, each with its own words."""
    assert FACTS["page_typical_watts"].value == FACTS["max_watts"].value == 420.0
    assert "Typical" in FACTS["page_typical_watts"].says and FACTS["page_typical_watts"].url == PAGE_URL
    assert "Max" in FACTS["max_watts"].says and FACTS["max_watts"].url == GUIDE_URL


def test_the_numbers_in_the_prose_are_the_engines():
    from app.leveling import leveled

    for level in (1, 2, 3, 4, 5):
        text = {s.phase: leveled(s, level).description for s in TRACE}
        assert "41.36" in text["link_thunderbolt"] and "25.92" in text["link_thunderbolt"]
        assert "52.22" in text["link_mini_dp"]
        assert "390" in text["pixels_vanish"]
        assert "61" in text["desk"] and "97.7" in text["desk"]
        assert "1.44" in text["scaling"] or level == 1
    assert "79.2%" in BY["link_mini_dp"].description and "1.30" in BY["lean_in"].description
    assert "3072 x 1728" in BY["scaling"].description and "56.73" in BY["scaling"].description


def test_every_product_figure_carries_the_sources_words_and_a_read_date():
    for key, f in FACTS.items():
        assert f.says and f.source and f.read == READ_ON == "2026-12-19", key
        assert f.url.startswith("https://www."), key
    assert sum(f.url == GUIDE_URL for f in FACTS.values()) >= 6
    assert FACTS["price_usd"].value == 2499.99
