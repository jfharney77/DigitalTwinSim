"""``app/memory.py`` against first principles and against the catalog item.

Every pinned figure is rebuilt here from Intel's and Dell's numbers with
exact fractions, sharing no code with the module under test."""

from __future__ import annotations

from fractions import Fraction

import pytest

import app.memory
from app import memory
from app.profiles import DELL, ESTIMATE, INTEL, SPEC_FIGURES
from twinkit.testing import assert_engine_is_pure

EUS = INTEL["execution_units"]
GHZ = Fraction(13, 10)
PEAK = EUS * ESTIMATE["flop_per_unit_cycle"] * GHZ          # GFLOP/s
ONE = Fraction(5200 * 8, 1000)                              # GB/s, one channel
TWO = 2 * ONE


def test_one_module_is_one_channel_and_two_are_two():
    assert memory.channels(1) == 1 and memory.channels(2) == 2
    assert memory.width_bits(1) == 64 and memory.width_bits(2) == 128
    with pytest.raises(ValueError):
        memory.channels(0)
    assert memory.MAX_CHANNELS == INTEL["max_channels"] == DELL["slots"]


def test_peak_bandwidth_at_5200():
    assert ONE == Fraction(416, 10) and TWO == Fraction(832, 10)
    assert memory.peak_gbps(1, 5200) == pytest.approx(41.6, abs=1e-12)
    assert memory.peak_gbps(2, 5200) == pytest.approx(83.2, abs=1e-12)
    assert memory.peak_gbps(2, 5200) == 2 * memory.peak_gbps(1, 5200)


def test_peak_bandwidth_at_the_manuals_other_rates():
    assert memory.peak_gbps(1, 4400) == pytest.approx(35.2, abs=1e-12)
    assert memory.peak_gbps(2, 4400) == pytest.approx(70.4, abs=1e-12)
    assert memory.peak_gbps(2, 3200) == pytest.approx(51.2, abs=1e-12)
    assert memory.peak_gbps(1, 2666) == pytest.approx(21.328, abs=1e-12)


def test_the_brand_rule_is_intels():
    assert memory.graphics_brand(1) == "Intel UHD Graphics"
    assert memory.graphics_brand(2) == "Intel Iris Xe Graphics"
    assert "128-bit (dual channel)" in INTEL["footnote"]
    assert "Intel UHD brand" in INTEL["footnote"]
    assert "single-channel memory" in INTEL["article"]


def test_the_graphics_ceiling_is_the_same_on_both_layouts():
    assert PEAK == Fraction(19968, 10)
    assert memory.peak_gflops(EUS, ESTIMATE["flop_per_unit_cycle"], 1.3) == pytest.approx(1996.8)


def test_ridge_points():
    assert PEAK / ONE == 48 and PEAK / TWO == 24
    assert memory.ridge_flop_per_byte(1996.8, 41.6) == pytest.approx(48)
    assert memory.ridge_flop_per_byte(1996.8, 83.2) == pytest.approx(24)


def test_the_roofline():
    peak = float(PEAK)
    # Below the one-channel ridge the rate doubles exactly.
    for w in (1, 5, 10, 20, 24):
        a1 = memory.attainable(w, peak, 41.6)
        a2 = memory.attainable(w, peak, 83.2)
        assert a2 == pytest.approx(2 * a1), w
        assert memory.bound(w, peak, 41.6) == "memory"
    # Above it nothing changes.
    for w in (48, 49, 64, 200):
        assert memory.attainable(w, peak, 41.6) == pytest.approx(peak), w
        assert memory.attainable(w, peak, 83.2) == pytest.approx(peak), w
    assert memory.bound(64, peak, 41.6) == "compute"
    # Between the two ridge points the gain is less than double.
    a1, a2 = memory.attainable(30, peak, 41.6), memory.attainable(30, peak, 83.2)
    assert a1 == pytest.approx(1248) and a2 == pytest.approx(peak)
    assert 1 < a2 / a1 < 2
    # The illustrative pass.
    assert memory.attainable(10, peak, 41.6) == pytest.approx(416)
    assert memory.attainable(10, peak, 83.2) == pytest.approx(832)


def test_scan_out():
    w, h, hz = DELL["panel"]
    exact = Fraction(w * h * 4 * hz, 10**9)
    assert exact == Fraction(995328, 10**6)
    scan = memory.scanout_gbps(w, h, 4, hz)
    assert scan == pytest.approx(0.995328)
    assert memory.scanout_share(scan, 41.6) == pytest.approx(float(exact / ONE))
    assert round(memory.scanout_share(scan, 41.6), 3) == 0.024
    assert round(memory.scanout_share(scan, 83.2), 3) == 0.012


def test_left_on_the_table():
    assert memory.left_on_the_table_gbps(1, 5200) == pytest.approx(41.6)
    assert memory.left_on_the_table_gbps(2, 5200) == 0
    assert memory.left_on_the_table_gbps(1, 4400) == pytest.approx(35.2)


def test_the_catalog_items_figures_beside_todays():
    """DCI-357's table, and what the sources read on 2026-12-18 changed.

    The arithmetic agrees. Two things do not: Dell's manual lists DDR5 at
    4400 MT/s on one chassis, where the item assumed 5200 throughout; and the
    item's "2 x 8 GB" build is in no list of Dell's for DDR5."""
    peak = float(PEAK)
    assert memory.peak_gbps(1, 5200) == pytest.approx(SPEC_FIGURES["one_module_gbps"])
    assert memory.peak_gbps(2, 5200) == pytest.approx(SPEC_FIGURES["two_module_gbps"])
    assert memory.ridge_flop_per_byte(peak, 41.6) == pytest.approx(SPEC_FIGURES["ridge_one"])
    assert memory.ridge_flop_per_byte(peak, 83.2) == pytest.approx(SPEC_FIGURES["ridge_two"])
    assert round(peak / 1000, 1) == SPEC_FIGURES["peak_tflops"]
    assert round(memory.attainable(10, peak, 41.6) / 1000, 2) == SPEC_FIGURES["pass_one_tflops"]
    assert round(memory.attainable(10, peak, 83.2) / 1000, 2) == SPEC_FIGURES["pass_two_tflops"]
    assert DELL["price"] == SPEC_FIGURES["price"]
    # Where today's reading differs from the item.
    assert DELL["ddr5_mts_data_only_chassis"] == 4400 != 5200
    assert memory.peak_gbps(1, 4400) < SPEC_FIGURES["one_module_gbps"]
    assert DELL["max_memory_gb"] == 16
    from app.profiles import LISTED_CONFIGURATIONS
    assert not [c for c in LISTED_CONFIGURATIONS if c[2] == "DDR5" and c[3] == 2]


def test_memory_module_is_pure():
    assert_engine_is_pure(app.memory)
    source = open(app.memory.__file__, encoding="utf-8").read()
    assert "import " not in source.replace("from __future__ import annotations", "")
