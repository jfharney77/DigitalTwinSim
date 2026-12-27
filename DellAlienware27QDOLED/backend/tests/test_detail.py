"""The detail model, pinned to DCI-352's figures and to first principles."""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

from app import detail
from app.profiles import AW2725D as D
from app.profiles import AW2725Q as Q
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(detail)


def test_a_pixel_is_one_arcminute_at_526_and_788_mm():
    assert detail.arcminute_distance_mm(Q) == pytest.approx(526, abs=0.5)
    assert detail.arcminute_distance_mm(D) == pytest.approx(788, abs=0.5)
    # Independently: the angle one pixel spans at that distance is 1/60 of a degree.
    for p in (Q, D):
        angle = math.degrees(math.atan(p.pitch_mm / detail.arcminute_distance_mm(p)))
        assert angle * 60 == pytest.approx(1.0, abs=1e-9)


def test_the_thresholds_are_pitch_times_refresh():
    assert detail.threshold_speed_mm_s(Q) == pytest.approx(36.7, abs=0.05)
    assert detail.threshold_speed_mm_s(Q) == pytest.approx(0.153 * 240)
    assert detail.threshold_speed_mm_s(D) == pytest.approx(64.2, abs=0.05)
    assert detail.threshold_speed_mm_s(D) == pytest.approx(0.2292 * 280)
    for p in (Q, D):
        v = detail.threshold_speed_mm_s(p)
        assert detail.limit(p, v) == "both"
        assert detail.limit(p, v * 0.999) == "pixel" and detail.limit(p, v * 1.001) == "motion"


def test_the_crossover_is_55_mm_a_second():
    """The spec's acceptance criterion: 55.0, give or take 0.1."""
    cross = detail.crossover_speed_mm_s(Q, D)
    assert cross == pytest.approx(55.0, abs=0.1)
    assert cross == pytest.approx(0.2292 * 240)
    assert detail.crossover_speed_mm_s(D, Q) == cross
    # About a tenth of the 587.5 mm screen a second.
    assert cross / Q.width_mm == pytest.approx(0.0936, abs=0.0005)
    # At the crossover the two really are equal, and they swap around it.
    assert detail.finest_detail_mm(Q, cross) == pytest.approx(detail.finest_detail_mm(D, cross))
    assert detail.winner(Q, D, cross) == "tie"
    assert detail.winner(Q, D, cross - 0.01) == "a" and detail.winner(Q, D, cross + 0.01) == "b"


def test_the_crossover_found_by_bisection_agrees():
    """A second route to the same number that never uses the closed form."""
    lo, hi = 0.0, 600.0
    f = lambda v: detail.finest_detail_mm(Q, v) - detail.finest_detail_mm(D, v)  # noqa: E731
    assert f(lo) < 0 < f(hi)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    assert lo == pytest.approx(detail.crossover_speed_mm_s(Q, D), abs=1e-6)


def test_no_crossover_when_one_panel_is_never_worse():
    same = SimpleNamespace(pitch_mm=0.153, hz=240)
    faster_and_finer = SimpleNamespace(pitch_mm=0.153, hz=280)
    coarse_and_slow = SimpleNamespace(pitch_mm=0.3, hz=120)
    assert detail.crossover_speed_mm_s(Q, same) is None
    assert detail.crossover_speed_mm_s(Q, faster_and_finer) is None
    assert detail.crossover_speed_mm_s(Q, coarse_and_slow) is None
    assert detail.rule_winner(Q, coarse_and_slow, 500.0) == "a" == detail.winner(Q, coarse_and_slow, 500.0)
    assert detail.rule_winner(Q, same, 10.0) == "tie" == detail.winner(Q, same, 10.0)


def test_above_both_thresholds_the_4k_panel_blurs_280_over_240():
    assert detail.fast_blur_ratio(Q, D) == pytest.approx(280 / 240)
    for v in (64.2, 100.0, 587.52, 600.0, 5000.0):
        assert detail.finest_detail_mm(Q, v) / detail.finest_detail_mm(D, v) == pytest.approx(280 / 240, abs=1e-3)
    # "About 17% blurrier".
    assert round((280 / 240 - 1) * 100) == 17


def test_still_the_4k_panel_is_one_and_a_half_times_finer():
    assert detail.finest_detail_mm(Q, 0) == 0.153 and detail.finest_detail_mm(D, 0) == 0.2292
    assert D.pitch_mm / Q.pitch_mm == pytest.approx(1.5, abs=0.005)


def test_pixels_per_second():
    assert detail.active_pixels_per_s(Q) == 1_990_656_000 == 3840 * 2160 * 240
    assert detail.active_pixels_per_s(D) == 1_032_192_000 == 2560 * 1440 * 280
    assert detail.active_pixels_per_s(Q) / detail.active_pixels_per_s(D) == pytest.approx(1.93, abs=0.005)


def test_movement_per_frame_at_one_screen_width_a_second():
    """The spec's table: 2.448 mm and 2.096 mm, each at its own panel's width."""
    assert Q.width_mm == pytest.approx(587.52) and D.width_mm == pytest.approx(586.752)
    assert detail.motion_mm_per_frame(Q.width_mm, Q.hz) == pytest.approx(2.448)
    assert detail.motion_mm_per_frame(D.width_mm, D.hz) == pytest.approx(2.096, abs=0.0005)


def test_the_response_time_the_model_leaves_out_is_small():
    """0.03 ms at one screen width a second: about 0.12 of a 4K pixel."""
    smear = detail.gtg_smear_mm(Q, Q.width_mm)
    assert smear == pytest.approx(0.0176, abs=0.0001)
    assert smear / Q.pitch_mm == pytest.approx(0.12, abs=0.005)


def test_the_rule_and_the_arithmetic_agree_at_every_speed():
    """The hero counter's claim, swept far more finely than the trace."""
    for i in range(0, 60_001):
        v = i / 100
        assert detail.winner(Q, D, v) == detail.rule_winner(Q, D, v), v


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        detail.motion_mm_per_frame(-1, 240)
    with pytest.raises(ValueError):
        detail.motion_mm_per_frame(10, 0)
