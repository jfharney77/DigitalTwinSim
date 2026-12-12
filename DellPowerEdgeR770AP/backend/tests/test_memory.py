"""The spec's table, reproduced exactly from app/memory.py (DCI-137)."""

from __future__ import annotations

import ast
import pathlib

import pytest

from app import memory
from app.memory import (
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    ESTIMATES,
    MAX_CAPACITY_GB,
    MRDIMM_MTS,
    RDIMM_MTS,
    capacity_tb,
    delivered_gbps,
    knee_cores,
    peak_gbps,
    per_core,
    ridge_flop_per_byte,
    sustained_gbps,
    table,
    TRIAD_FLOP_PER_BYTE,
)
from twinkit.testing import assert_engine_is_pure


def test_the_table_is_the_specs_table():
    rows = {r.id: r for r in table()}
    assert (rows["r770"].channels, rows["r770"].peak_gbps, rows["r770"].cores, rows["r770"].gbps_per_core) == (8, 409.6, 86, 4.76)
    assert (rows["r770ap"].channels, rows["r770ap"].peak_gbps, rows["r770ap"].cores, rows["r770ap"].gbps_per_core) == (12, 614.4, 128, 4.8)
    assert (rows["mrdimm"].channels, rows["mrdimm"].peak_gbps, rows["mrdimm"].gbps_per_core) == (12, 844.8, 6.6)


def test_the_mrdimm_row_is_a_counterfactual_that_cites_intel_and_dells_omission():
    row = next(r for r in table() if r.id == "mrdimm")
    assert row.basis == "counterfactual"
    assert "Intel" in row.note and "Dell" in row.note and "RDIMM only" in row.note
    assert "Not a buyable option" in row.note
    assert "not on Dell's spec sheet" in row.machine


def test_per_socket_rises_one_and_a_half_times_and_per_core_barely_moves():
    assert peak_gbps(12, 6400) / peak_gbps(8, 6400) == pytest.approx(1.5)
    assert per_core(12, 6400, 128) / per_core(8, 6400, 86) == pytest.approx(1.008, abs=0.001)


def test_capacity_at_128_gb_is_dells_3_tb_and_larger_is_refused():
    assert capacity_tb(128) == 3.0
    assert 24 * 128 == MAX_CAPACITY_GB
    with pytest.raises(ValueError):
        capacity_tb(256)


def test_delivered_never_exceeds_eta_times_peak_and_is_flat_past_the_knee():
    ceiling = sustained_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
    knee = knee_cores(CHANNELS_PER_SOCKET, RDIMM_MTS)
    prev = 0.0
    for n in range(0, CORES_PER_SOCKET + 1):
        got = delivered_gbps(n, CHANNELS_PER_SOCKET, RDIMM_MTS)
        assert got <= ceiling + 1e-9
        assert got >= prev
        if n > knee:
            assert got == ceiling
        prev = got


def test_the_triad_is_memory_bound_at_the_ridge():
    ridge = ridge_flop_per_byte(CORES_PER_SOCKET, CHANNELS_PER_SOCKET, RDIMM_MTS)
    assert TRIAD_FLOP_PER_BYTE < ridge


def test_every_estimate_is_flagged_in_the_module_and_listed():
    text = pathlib.Path(memory.__file__).read_text()
    for name in ("B_CORE_GBPS", "ETA", "AVX_CLOCK_GHZ"):
        assert name in ESTIMATES
        i = text.index(f"\n{name} = ")
        assert "ESTIMATE" in text[max(0, i - 400):i], name
    assert "processor_watts" in ESTIMATES


def test_readme_lists_every_estimate():
    readme = (pathlib.Path(__file__).resolve().parents[2] / "README.md").read_text()
    for name in ESTIMATES:
        assert f"`{name}`" in readme, name


def test_memory_module_is_pure():
    assert_engine_is_pure(memory)
