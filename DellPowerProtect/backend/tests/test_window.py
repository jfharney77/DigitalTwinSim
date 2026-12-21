"""The replication-window arithmetic (DCI-395), pinned and re-derived.

Every expected value here is worked from first principles in the test (bytes,
bits and seconds), not read back from ``app/window.py``."""

from __future__ import annotations

import pytest

import app.window as window_module
from app.window import (
    ETA,
    MAX_SUPPORTED_GBPS,
    PERIOD_H,
    RECOMMENDED_GBPS,
    SETUP_MIN,
    WINDOW_H,
    exposure,
    max_unique_tb,
    open_hours,
    required_gbps,
    transfer_seconds,
)
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(window_module)


def test_the_defaults_are_the_documented_ones():
    assert (ETA, SETUP_MIN, WINDOW_H, PERIOD_H) == (0.9, 5.0, 1.0, 24.0)
    # Dell's reference architecture: 10 Gb/s preferred, supported up to 25.
    assert (RECOMMENDED_GBPS, MAX_SUPPORTED_GBPS) == (10.0, 25.0)


def test_the_main_traces_one_hour_needs_55_6_gbps():
    # 25 TB = 25e12 bytes = 2e14 bits in 3,600 s.
    assert required_gbps(25, 1) == pytest.approx(25e12 * 8 / 3600 / 1e9)
    assert round(required_gbps(25, 1), 1) == 55.6
    # At 90% efficiency that is a 61.7 Gb/s line rate, past Dell's 25.
    assert round(required_gbps(25, 1) / ETA, 1) == 61.7 > MAX_SUPPORTED_GBPS


@pytest.mark.parametrize(
    "gbps, seconds, hours",
    [(10, 22_222, 6.17), (25, 8_889, 2.47), (100, 2_222, 0.62)],
)
def test_the_first_copy_of_25_tb(gbps, seconds, hours):
    got = transfer_seconds(25, gbps, 0.9)
    assert got == pytest.approx(25e12 * 8 / (0.9 * gbps * 1e9))
    assert round(got) == seconds
    assert round(open_hours(25, gbps, 0.9, setup_min=0), 2) == hours


def test_the_first_copy_with_setup_is_6_26_hours():
    assert round(open_hours(25, 10), 2) == 6.26


def test_an_ordinary_day_is_889_seconds_and_about_one_percent():
    assert round(transfer_seconds(1, 10, 0.9)) == 889
    without = exposure(open_hours(1, 10, 0.9, setup_min=0))
    with_setup = exposure(open_hours(1, 10, 0.9, setup_min=5))
    assert round(without * 100, 1) == 1.0
    assert round(with_setup * 100, 1) == 1.4
    assert round(open_hours(1, 10) * 60, 1) == 19.8


def test_a_one_hour_window_carries_3_7_tb_or_74_tb_written():
    carries = max_unique_tb(10, 0.9, window_h=1, setup_min=5)
    assert carries == pytest.approx(0.9 * 10e9 * 3300 / 8 / 1e12)
    assert round(carries, 2) == 3.71
    assert round(carries * 20) == 74  # at the story's 20:1


@pytest.mark.parametrize("gbps", [1, 10, 25, 100])
@pytest.mark.parametrize("window_h", [0.5, 1, 4, 24])
def test_the_window_capacity_is_the_inverse_of_the_open_time(gbps, window_h):
    carries = max_unique_tb(gbps, ETA, window_h, SETUP_MIN)
    assert open_hours(carries, gbps) == pytest.approx(window_h)


def test_a_window_shorter_than_its_setup_carries_nothing():
    assert max_unique_tb(10, 0.9, window_h=0.05, setup_min=5) == 0


def test_open_time_scales_as_the_division_says():
    assert open_hours(2, 10, setup_min=0) == pytest.approx(2 * open_hours(1, 10, setup_min=0))
    assert open_hours(1, 20, setup_min=0) == pytest.approx(open_hours(1, 10, setup_min=0) / 2)
    assert open_hours(0, 10) == pytest.approx(SETUP_MIN / 60)


@pytest.mark.parametrize(
    "call",
    [
        lambda: transfer_seconds(-1, 10),
        lambda: transfer_seconds(1, 0),
        lambda: transfer_seconds(1, 10, eta=0),
        lambda: transfer_seconds(1, 10, eta=1.1),
        lambda: open_hours(1, 10, setup_min=-1),
        lambda: exposure(1, 0),
        lambda: max_unique_tb(0),
        lambda: required_gbps(1, 0),
    ],
)
def test_nonsense_inputs_are_refused(call):
    with pytest.raises(ValueError):
        call()
