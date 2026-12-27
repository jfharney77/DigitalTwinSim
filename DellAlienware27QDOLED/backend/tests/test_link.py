"""The link table: Dell's pixel clock where it was read, estimates where not."""

from __future__ import annotations

import pytest

from app import link
from app.engine import D_GUIDE_CLOCK_MHZ, clocks, link_rows
from app.profiles import FACTS
from twinkit.testing import assert_engine_is_pure

ROWS = {r.id: r for r in link_rows()}


def test_the_module_is_pure():
    assert_engine_is_pure(link)


def test_capacities():
    assert link.capacity_gbps("dp14") == 25.92 == round(4 * 8.1 * 0.8, 2)
    assert link.capacity_gbps("hdmi21") == 42.67 == round(48 * 16 / 18, 2)
    with pytest.raises(ValueError):
        link.capacity_gbps("vga")


def test_the_specs_estimate_for_the_aw2725q():
    """DCI-352: about 2,285 MHz, 68.6 Gb/s at 10 bits, 54.8 at 8; at most
    about 11.3 bits a pixel on DisplayPort 1.4 and 18.7 on HDMI 2.1."""
    clock = link.cvt_rb2(3840, 2160, 240)
    assert link.v_total(2160, 240) == 2429
    assert clock == pytest.approx(2285.2, abs=0.05)
    assert clock == pytest.approx(3920 * 2429 * 240 / 1e6)
    assert link.stream_gbps(clock, 30) == pytest.approx(68.6, abs=0.05)
    assert link.stream_gbps(clock, 24) == pytest.approx(54.8, abs=0.05)
    assert link.max_bits_per_pixel(clock, "dp14") == pytest.approx(11.3, abs=0.05)
    assert link.max_bits_per_pixel(clock, "hdmi21") == pytest.approx(18.7, abs=0.05)


def test_neither_port_carries_the_aw2725q_at_240_hz_uncompressed_under_either_estimate():
    for basis in ("rb2", "rb1"):
        for port in link.PORTS:
            for bits in (8, 10):
                row = ROWS[f"aw2725q-{basis}-{port}-{bits}"]
                assert row.clock_is_estimate and not row.fits, row.id
                assert row.fits_with_dsc, row.id
    assert ROWS["aw2725q-rb1-dp14-10"].clock_mhz == 2331.84
    assert ROWS["aw2725q-rb2-dp14-10"].gbps_at_dsc_max == 22.85  # 68.56 / 3, inside 25.92


def test_the_aw2725d_the_specs_estimate_beside_dells_own_table():
    """The spec estimated 1,222 MHz (36.7 Gb/s at 10 bits). Dell's guide
    prints 1258.75 MHz, which is 37.76 Gb/s. Both are pinned; the conclusion
    is the same under both."""
    spec = link.cvt_rb2(2560, 1440, 280)
    assert spec == pytest.approx(1222, abs=0.5)
    assert link.stream_gbps(spec, 30) == pytest.approx(36.7, abs=0.05)
    assert D_GUIDE_CLOCK_MHZ == 1258.75 == FACTS["d_clock_mhz"].value
    assert link.stream_gbps(D_GUIDE_CLOCK_MHZ, 30) == pytest.approx(37.76, abs=0.005)
    for basis in ("guide", "rb2"):
        assert ROWS[f"aw2725d-{basis}-hdmi21-10"].fits       # HDMI 2.1 at 10 bit, as Dell lists
        assert ROWS[f"aw2725d-{basis}-hdmi21-8"].fits
        assert not ROWS[f"aw2725d-{basis}-dp14-8"].fits      # DisplayPort 1.4 needs DSC even at 8
        assert not ROWS[f"aw2725d-{basis}-dp14-10"].fits
    assert not ROWS["aw2725d-guide-dp14-8"].clock_is_estimate


def test_dells_aw2725d_row_is_reduced_blanking_with_a_160_pixel_blank():
    """Dell's row is 462.776 kHz at 279.961 Hz: 1653 lines, and 1258.75 MHz
    over 462.776 kHz is 2720 pixels a line, 160 of blanking. The 160-pixel
    estimate lands within Dell's 0.25 MHz step of the printed clock."""
    line_khz = FACTS["d_line_khz"].value
    assert round(line_khz * 1000 / 279.961) == 1653 == link.v_total(1440, 280)
    assert round(D_GUIDE_CLOCK_MHZ * 1000 / line_khz) == 2720 == 2560 + link.H_BLANK_RB1
    assert abs(link.cvt_rb(2560, 1440, 280, link.H_BLANK_RB1) - D_GUIDE_CLOCK_MHZ) < 0.25


def test_every_row_says_what_dell_says_and_which_clock_it_used():
    assert len(ROWS) == len(clocks()) * len(link.PORTS) * 2 == 16
    for row in ROWS.values():
        assert row.dell_says and row.clock_label
        assert row.clock_is_estimate == (row.clock_basis != "guide")
        assert row.share == pytest.approx(row.gbps / row.capacity_gbps, abs=0.002)
        assert row.fits == (row.gbps <= row.capacity_gbps)
    assert "does not say" in ROWS["aw2725q-rb2-hdmi21-8"].dell_says
    assert "DSC" in ROWS["aw2725q-rb2-dp14-8"].dell_says
