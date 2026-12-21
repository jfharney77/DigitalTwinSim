"""twinkit.displaytiming: DCI-337's table of modes and DCI-339's scan times,
pinned row by row, and rebuilt by a second route."""

from __future__ import annotations

import ast
import math
import pathlib

import pytest

from twinkit import displaytiming as dt
from twinkit.displaytiming import DP14_HBR3, HDMI_TMDS, Timing, cvt_rb2

W, H = 1920, 1080


# DCI-337's table: refresh, v_total, pixel clock MHz, line time us, top half ms.
@pytest.mark.parametrize(
    "hz, v_total, clock_mhz, line_us, mid_ms",
    [
        (144, 1157, 333.216, 6.002, 3.241),
        (240, 1215, 583.2, 3.429, 1.852),
        (255, 1224, 624.24, 3.204, 1.730),
        (320, 1267, 810.88, 2.466, 1.332),
    ],
)
def test_reduced_blanking_rows(hz, v_total, clock_mhz, line_us, mid_ms):
    t = cvt_rb2(W, H, hz)
    assert t.v_total == v_total
    assert t.h_total == 2000
    assert t.pixel_clock_hz / 1e6 == pytest.approx(clock_mhz, abs=1e-6)
    assert t.line_time_s * 1e6 == pytest.approx(line_us, abs=0.001)
    assert t.mid_screen_s * 1e3 == pytest.approx(mid_ms, abs=0.001)


def test_the_vertical_blank_is_the_fewest_lines_over_460_microseconds():
    for hz in range(24, 500):
        t = cvt_rb2(W, H, hz)
        assert t.v_blank_s * 1e6 > 460.0
        shorter = Timing(W, H, 80, t.v_total - 1, hz)
        # One line fewer, at that shorter frame's own line time, is too short.
        assert shorter.v_blank_s * 1e6 <= 460.0 + 1e-9 or shorter.v_blank == 0


def test_the_specs_ceiling_form_agrees_with_the_kernels():
    """DCI-337 wrote v_total = ceil(v / (1 - 460 us x hz)); the module uses the
    kernel's floor-plus-one on the line period. They agree wherever the ratio
    is not a whole number."""
    for hz in range(24, 500):
        ratio = H / (1 - 460e-6 * hz)
        if abs(ratio - round(ratio)) > 1e-6:
            assert cvt_rb2(W, H, hz).v_total == math.ceil(ratio)


def test_255_hz_does_not_fit_tmds_under_reduced_blanking():
    t = cvt_rb2(W, H, 255)
    assert not dt.fits(HDMI_TMDS, t)
    assert dt.link_use(HDMI_TMDS, t) == pytest.approx(1.0404, abs=1e-4)


def test_the_tightest_255_hz_timing_on_tmds():
    t = dt.tightest_fit(HDMI_TMDS, W, H, 255)
    assert t is not None
    assert t.v_total == 1176 and t.v_blank == 96
    assert t.pixel_clock_hz == 599_760_000
    assert dt.fits(HDMI_TMDS, t)
    assert not dt.fits(HDMI_TMDS, Timing(W, H, 80, 1177, 255))
    assert t.v_blank_s * 1e3 == pytest.approx(0.320, abs=0.001)
    assert t.line_time_s * 1e6 == pytest.approx(3.335, abs=0.001)
    assert t.mid_screen_s * 1e3 == pytest.approx(1.801, abs=0.001)


def test_tmds_runs_out_at_246_hz_under_reduced_blanking():
    assert dt.max_refresh_hz_rb2(HDMI_TMDS, W, H) == 246
    assert cvt_rb2(W, H, 246).pixel_clock_hz == 599_256_000
    assert cvt_rb2(W, H, 247).pixel_clock_hz == 602_186_000


def test_displayport_14_ceilings_for_this_panel():
    assert DP14_HBR3.payload_bps == pytest.approx(25.92e9)
    assert dt.max_refresh_hz_rb2(DP14_HBR3, W, H, 8) == 406
    assert dt.max_refresh_hz_rb2(DP14_HBR3, W, H, 10) == 337


def test_320_hz_on_displayport_at_8_and_10_bits():
    t = cvt_rb2(W, H, 320)
    assert dt.stream_bps(t, 8) / 1e9 == pytest.approx(19.461, abs=0.001)
    assert dt.stream_bps(t, 10) / 1e9 == pytest.approx(24.326, abs=0.001)
    assert dt.link_use(DP14_HBR3, t, 8) == pytest.approx(0.7508, abs=1e-4)
    assert dt.link_use(DP14_HBR3, t, 10) == pytest.approx(0.9385, abs=1e-4)


def test_deeper_colour_raises_the_tmds_character_rate():
    assert dt.max_pixel_clock_hz(HDMI_TMDS, 8) == 600e6
    assert dt.max_pixel_clock_hz(HDMI_TMDS, 10) == 480e6
    assert dt.max_refresh_hz_rb2(HDMI_TMDS, W, H, 10) < 246


def test_what_the_faster_modes_buy_at_mid_screen():
    """DCI-337's third consequence: 255 Hz on HDMI draws the top half 0.05 ms
    sooner than 240 Hz; 320 Hz on DisplayPort 0.52 ms sooner."""
    m240 = cvt_rb2(W, H, 240).mid_screen_s * 1e3
    hdmi = dt.tightest_fit(HDMI_TMDS, W, H, 255).mid_screen_s * 1e3
    dp = cvt_rb2(W, H, 320).mid_screen_s * 1e3
    assert m240 - hdmi == pytest.approx(0.051, abs=0.001)
    assert m240 - dp == pytest.approx(0.520, abs=0.001)


def test_a_frame_is_its_lines():
    """A second route to every derived time: count pixel periods."""
    for t in (cvt_rb2(W, H, 240), dt.tightest_fit(HDMI_TMDS, W, H, 255), cvt_rb2(2560, 1440, 144)):
        period = 1.0 / t.pixel_clock_hz
        assert t.line_time_s == pytest.approx(t.h_total * period, rel=1e-12)
        assert t.frame_time_s == pytest.approx(t.h_total * t.v_total * period, rel=1e-12)
        assert t.active_scan_s + t.v_blank_s == pytest.approx(t.frame_time_s, rel=1e-12)
        assert t.mid_screen_s == pytest.approx(t.active_scan_s / 2, rel=1e-12)


def test_bad_timings_are_refused():
    with pytest.raises(ValueError):
        Timing(1920, 1080, 80, 1000, 60)
    with pytest.raises(ValueError):
        Timing(1920, 1080, 80, 1100, 0)
    with pytest.raises(ValueError):
        cvt_rb2(1920, 1080, 2200)
    assert dt.tightest_fit(HDMI_TMDS, 3840, 2160, 240) is None


def test_the_module_is_pure():
    tree = ast.parse(pathlib.Path(dt.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module)
    assert imported <= {"__future__", "math", "dataclasses"}
