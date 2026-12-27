"""The trace: the shared invariants, then this twin's own."""

from __future__ import annotations

import pytest

import app.engine
import app.layouts
import app.profiles
from app import memory
from app.anatomy import ANATOMY
from app.engine import (
    AS_SOLD, BUILDS, DATA_ONLY, HEAVY, PHASE_ORDER, SCENARIO_IDS, SCENARIOS,
    figures, roofline, simulate,
)
from app.profiles import DELL, ESTIMATE, INTEL, SOURCES
from twinkit.testing import (
    TraceProfile, assert_deterministic, assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY = {sc: {s.phase: s for s in simulate(sc)} for sc in SCENARIO_IDS}


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_trace_invariants(scenario):
    trace = simulate(scenario)
    assert_trace_invariants(trace, PROFILE)
    assert [s.phase for s in trace] == list(PHASE_ORDER)


def test_deterministic_and_pure():
    assert_deterministic(simulate)
    for module in (app.engine, app.layouts, app.profiles):
        assert_engine_is_pure(module)


def test_unknown_scenario():
    with pytest.raises(KeyError):
        simulate("nope")
    assert set(BUILDS) == set(SCENARIO_IDS) == {s.id for s in SCENARIOS}
    assert SCENARIO_IDS[0] == AS_SOLD


def test_the_default_trace_is_the_pinned_one():
    d = BY[AS_SOLD]
    assert d["enumerate"].modules == 1 and d["enumerate"].module_layout == "1 x 16 GB"
    assert d["enumerate"].speed_mts == 5200
    assert d["enumerate"].peak_gbps == 41.6 and d["enumerate"].memory_width_bits == 64
    assert d["brand"].graphics_brand == "Intel UHD Graphics"
    assert d["render"].attainable_gflops == 416.0 and d["render"].bound == "memory"
    assert d["render"].ridge_flop_per_byte == 48.0
    assert d["render"].peak_gflops == 1996.8
    assert d["reboot"].module_layout == "2 x 8 GB" and d["reboot"].peak_gbps == 83.2
    assert d["reboot"].memory_width_bits == 128
    assert d["reboot"].graphics_brand == "Intel Iris Xe Graphics"
    assert d["render2"].attainable_gflops == 832.0 and d["render2"].ridge_flop_per_byte == 24.0
    assert round(d["render"].scanout_share, 3) == 0.024
    assert round(d["render2"].scanout_share, 3) == 0.012


def test_bandwidth_left_on_the_table_is_computed_not_typed():
    d = BY[AS_SOLD]
    assert d["boxed"].bandwidth_left_on_the_table_gbps == 41.6
    assert d["done"].bandwidth_left_on_the_table_gbps == 0
    for scenario in SCENARIO_IDS:
        for s in simulate(scenario):
            assert s.bandwidth_left_on_the_table_gbps == pytest.approx(
                memory.left_on_the_table_gbps(s.modules, s.speed_mts), abs=1e-4)


@pytest.mark.parametrize("scenario", SCENARIO_IDS)
def test_the_ledger_closes_on_every_step(scenario):
    """Installed plus left on the table is the two-channel figure, and every
    figure on a step follows from its module count and transfer rate."""
    for s in simulate(scenario):
        assert s.peak_gbps + s.bandwidth_left_on_the_table_gbps == pytest.approx(
            s.max_gbps, abs=1e-9)
        assert s.channels == s.modules and s.memory_width_bits == 64 * s.channels
        assert s.peak_gbps == pytest.approx(s.channels * s.speed_mts * 8 / 1000)
        assert s.modules * s.module_gb == 16 <= DELL["max_memory_gb"]
        assert s.module_gb in DELL["slot_sizes_gb"]
        assert s.graphics_brand == memory.graphics_brand(s.channels)
        assert s.attainable_gflops == pytest.approx(
            min(s.peak_gflops, s.workload_flop_per_byte * s.peak_gbps), abs=1e-3)
        assert s.attainable_gflops <= s.peak_gflops
        assert s.ridge_flop_per_byte * s.peak_gbps == pytest.approx(s.peak_gflops, rel=1e-4)
        assert s.rendering == (s.phase in ("render", "render2"))
        assert s.powered == (s.phase not in ("boxed", "upgrade"))


def test_the_graphics_never_lose_units_only_bandwidth():
    for scenario in SCENARIO_IDS:
        peaks = {s.peak_gflops for s in simulate(scenario)}
        assert peaks == {1996.8}
    assert INTEL["execution_units"] * ESTIMATE["flop_per_unit_cycle"] * INTEL["graphics_max_ghz"] \
        == pytest.approx(1996.8)


def test_the_rate_exactly_doubles_below_the_ridge():
    for scenario in (AS_SOLD, DATA_ONLY):
        d = BY[scenario]
        assert d["render"].workload_flop_per_byte < d["render"].ridge_flop_per_byte
        assert d["render2"].attainable_gflops == 2 * d["render"].attainable_gflops
        assert d["render2"].peak_gbps == 2 * d["render"].peak_gbps


def test_the_rate_is_unchanged_above_the_one_module_ridge():
    d = BY[HEAVY]
    assert d["render"].workload_flop_per_byte == 64 > 48 == d["render"].ridge_flop_per_byte
    assert d["render"].attainable_gflops == d["render2"].attainable_gflops == 1996.8
    assert d["render"].bound == d["render2"].bound == "compute"
    # The name still changes.
    assert d["render"].graphics_brand != d["render2"].graphics_brand
    assert "graphics card" not in d["done"].label


def test_the_4400_chassis():
    d = BY[DATA_ONLY]
    assert d["enumerate"].speed_mts == DELL["ddr5_mts_data_only_chassis"] == 4400
    assert d["enumerate"].peak_gbps == 35.2 and d["reboot"].peak_gbps == 70.4
    assert d["render"].attainable_gflops == 352.0 and d["render2"].attainable_gflops == 704.0
    assert d["render"].ridge_flop_per_byte == pytest.approx(56.7273)
    assert d["brand"].graphics_brand == "Intel UHD Graphics"


def test_the_prose_quotes_the_numbers_the_steps_carry():
    for scenario in SCENARIO_IDS:
        f = figures(BUILDS[scenario])
        d = BY[scenario]
        assert f"{f['one']:g} GB/s" in d["enumerate"].description
        assert f"{f['one']:g} GB/s" in d["enumerate"].label
        assert f"{f['two']:g} GB/s" in d["reboot"].description
        assert str(f["mts"]) in d["boxed"].description
        assert "illustrative" in d["render"].description
        assert "estimate" in d["render"].description
        assert "what-if" in d["upgrade"].description
        assert "no two-module DDR5 build" in d["upgrade"].description


def test_no_step_says_the_graphics_lose_units():
    for scenario in SCENARIO_IDS:
        for s in simulate(scenario):
            text = s.description.lower()
            assert "fewer units" not in text and "loses units" not in text


def test_roofline_points():
    r = roofline()
    assert r.ridge_one == 48.0 and r.ridge_two == 24.0 and r.peak_gflops == 1996.8
    xs = [p.flop_per_byte for p in r.points]
    assert xs == sorted(xs) and 24.0 in xs and 48.0 in xs
    for p in r.points:
        assert p.one_channel_gflops <= p.two_channel_gflops <= r.peak_gflops
        assert p.one_channel_gflops == pytest.approx(min(1996.8, p.flop_per_byte * 41.6))
    r44 = roofline(DATA_ONLY)
    assert r44.ridge_one == pytest.approx(56.7273) and r44.ridge_two == pytest.approx(28.3636)
    assert roofline(HEAVY).workload_flop_per_byte == 64


def test_every_source_is_a_real_address_and_the_unread_one_says_so():
    for label, url in SOURCES.values():
        assert url.startswith("https://")
    assert "not opened" in SOURCES["dell-kb"][0]
    assert "mirror" in SOURCES["dell-manual"][0]
    assert "summarised" in SOURCES["intel-spec"][0]
