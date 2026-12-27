"""What the engine's "no separate blanking" leaves out (DCI-339).

The engine takes one scan to last a whole ceiling period. With a real video
timing a frame is its picture lines plus a vertical blank, so the picture is
drawn in less than the period. ``twinkit.displaytiming`` gives the size of the
difference for a 1920 x 1080 timing at this twin's ceiling; nothing served
changes, and the trace keeps its simplification.
"""

from __future__ import annotations

import pytest

from app.engine import MAX_REFRESH_HZ, SCAN_TICKS, TICKS_PER_MS, TICKS_PER_SECOND
from twinkit import displaytiming as dt


def test_a_scan_is_one_ceiling_period_in_the_engine():
    assert SCAN_TICKS * MAX_REFRESH_HZ == TICKS_PER_SECOND
    assert SCAN_TICKS / TICKS_PER_MS == pytest.approx(1000 / MAX_REFRESH_HZ)


def test_the_picture_lines_take_five_sixths_of_that_period():
    """Estimate: reduced blanking v2 at the ceiling rate. The 460 microsecond
    blank is a sixth of a 2.78 ms period at 360 Hz."""
    timing = dt.cvt_rb2(1920, 1080, MAX_REFRESH_HZ)
    engine_scan_ms = SCAN_TICKS / TICKS_PER_MS
    assert timing.frame_time_s * 1e3 == pytest.approx(engine_scan_ms)
    assert timing.v_total == 1295
    assert timing.active_scan_s * 1e3 == pytest.approx(2.317, abs=0.001)
    assert timing.active_scan_s / timing.frame_time_s == pytest.approx(0.834, abs=0.001)
    # So the engine's scan is 0.461 ms longer than the picture's.
    assert engine_scan_ms - timing.active_scan_s * 1e3 == pytest.approx(0.461, abs=0.001)
    # NvidiaReflex measures to mid-screen: half the picture's scan.
    assert timing.mid_screen_s * 1e3 == pytest.approx(1.158, abs=0.001)
