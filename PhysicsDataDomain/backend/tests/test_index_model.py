"""The index model against limiting cases, hand calculations, the two tables
in DCI-053 and a seeded simulation (``tests/lpc_simulation.py``)."""

from __future__ import annotations

import math

import pytest

import app.index_model as index_model
from app.index_model import (
    bloom_fpr,
    ingest_ceilings,
    io_per_chunk,
    miss_rate_finite,
    miss_rate_inf,
    miss_rate_single,
    restore_ceiling,
    segment_miss_rate,
)
from twinkit.testing import assert_engine_is_pure

from .lpc_simulation import simulate_miss_rates

# The spec's worked geometry: 576 chunks per container, 128 per region.
K, S_REGION = 576, 128
ROWS = [
    # c, n, m_1 formula, m_inf formula (DCI-053 section 4, as printed)
    (0.01, 1, 0.00181, 0.00175),
    (0.01, 30, 0.00521, 0.00226),
    (0.01, 90, 0.00821, 0.00311),
    (0.03, 1, 0.00197, 0.00179),
    (0.03, 7, 0.00425, 0.00211),
    (0.03, 30, 0.00815, 0.00313),
    (0.03, 90, 0.00939, 0.00380),
    (0.10, 7, 0.00729, 0.00297),
    (0.10, 90, 0.00917, 0.00391),
]


@pytest.fixture(scope="module")
def sims():
    return {
        (c, n): simulate_miss_rates(c, n, K, S_REGION, [1, None, 32, 8, 128])
        for c, n, _m1, _minf in ROWS
    }


def test_the_module_is_pure():
    assert_engine_is_pure(index_model)


# --- The Summary Vector ------------------------------------------------------

def test_bloom_optimum_is_0_6185_to_the_bits_per_item():
    for b in (4, 8, 13, 20):
        assert bloom_fpr(b) == pytest.approx(0.6185 ** b, rel=2e-3)
        # The optimum is what the fixed-k formula gives at k = b ln 2 ...
        assert bloom_fpr(b) == pytest.approx(bloom_fpr(b, b * math.log(2)), rel=1e-12)
        # ... and no whole number of hashes does better.
        assert all(bloom_fpr(b, k) >= bloom_fpr(b) for k in range(1, 30))


def test_bloom_matches_the_papers_design_point():
    """FAST 2008 section 4.1: m/n = 8 and k = 4 for a 2% false-positive rate."""
    assert bloom_fpr(8, 4) == pytest.approx(0.024, abs=0.001)
    # Hand calculation: (1 - e^-0.5)^4 = 0.39347^4.
    assert bloom_fpr(8, 4) == pytest.approx(0.39347 ** 4, rel=1e-4)


def test_bloom_limits():
    assert bloom_fpr(0) == 1.0 and bloom_fpr(0, 4) == 1.0
    assert bloom_fpr(1e9, 4) < 1e-30
    rates = [bloom_fpr(b, 4) for b in (2, 4, 6, 8, 12, 16, 32)]
    assert rates == sorted(rates, reverse=True)


# --- The miss rate -------------------------------------------------------------

def test_the_day_after_a_full_costs_one_load_per_container():
    for c in (0.0, 0.01, 0.03, 0.2):
        # Every container of the full still holds a live region (to within
        # c^r), so m = 1 / (K (1 - c)).
        assert miss_rate_inf(c, 1, K, S_REGION) == pytest.approx(
            (1 - c ** (K / S_REGION)) / (K * (1 - c)), rel=1e-12)
    assert miss_rate_inf(0.0, 1, K, S_REGION) == pytest.approx(1 / K)


def test_no_change_means_no_fragmentation_at_any_depth():
    for n in (1, 10, 400):
        assert miss_rate_inf(0.0, n, K, S_REGION) == pytest.approx(1 / K)
        # With nothing changing the stored extent is the whole image.
        assert miss_rate_single(0.0, n, K, S_REGION) == pytest.approx(1 / K)
        assert miss_rate_finite(0.0, n, K, S_REGION, 4) == pytest.approx(1 / K)


def test_fragmentation_is_bounded_by_one_load_per_region():
    """The most fragmentation can cost: each surviving region in its own
    container, m = 1/s, which is K/s times the unfragmented 1/K."""
    for c in (0.01, 0.03, 0.1, 0.3):
        prev = 0.0
        for n in (1, 2, 5, 20, 90, 365, 2000):
            m = miss_rate_inf(c, n, K, S_REGION)
            assert m >= prev - 1e-15, "deeper chains never fragment less"
            assert m <= 1 / S_REGION + 1e-12
            prev = m
    # A region is the unit of locality: with one region per container there
    # is nothing to fragment.
    for n in (1, 30, 300):
        assert miss_rate_inf(0.05, n, 128, 128) == pytest.approx(1 / 128, rel=1e-9)


def test_hand_calculation_two_incrementals():
    """c = 0.5, n = 2, K = 4 chunks, s = 2 (r = 2). Full: N/4 containers, each
    region live with 0.25, touched 1 - 0.75^2 = 0.4375. Yesterday: N/8
    containers, live 0.5, touched 0.75. Duplicates: N/2.
    m = (0.4375/4 + 0.5 x 0.75/4) / 0.5 = 0.40625."""
    assert miss_rate_inf(0.5, 2, 4, 2) == pytest.approx(0.40625, rel=1e-12)


def test_formulas_reproduce_the_spec_table():
    for c, n, m1, minf in ROWS:
        assert miss_rate_single(c, n, K, S_REGION) == pytest.approx(m1, abs=6e-6), (c, n)
        assert miss_rate_inf(c, n, K, S_REGION) == pytest.approx(minf, abs=6e-6), (c, n)


def test_large_cache_formula_matches_the_simulation_within_5_percent(sims):
    for c, n, _m1, _minf in ROWS:
        sim = sims[(c, n)][None]
        assert miss_rate_inf(c, n, K, S_REGION) == pytest.approx(sim, rel=0.05), (c, n)


def test_single_container_formula_is_an_upper_approximation(sims):
    """m_1 assumes extents start anywhere in a container; they start on region
    boundaries, so it runs high. Documented, not used by the engine."""
    for c, n, _m1, _minf in ROWS:
        sim = sims[(c, n)][1]
        formula = miss_rate_single(c, n, K, S_REGION)
        assert sim <= formula <= 1.15 * sim, (c, n, sim, formula)


def test_finite_cache_approximation_tracks_the_simulation(sims):
    for c, n, _m1, _minf in ROWS:
        for size in (8, 32, 128):
            sim = sims[(c, n)][size]
            assert miss_rate_finite(c, n, K, S_REGION, size) == pytest.approx(sim, rel=0.10), (
                c, n, size)


def test_cache_size_matters_and_then_stops_mattering(sims):
    # At 32 containers and 90 days the miss rate is about 1.5x the large-cache
    # value: the cache size is a parameter, not an assumption.
    assert sims[(0.03, 90)][32] > 1.4 * sims[(0.03, 90)][None]
    for c, n, _m1, _minf in ROWS:
        row = sims[(c, n)]
        assert row[1] >= row[8] >= row[32] >= row[128] >= row[None]
        # A large cache reaches the bound, and the approximation agrees.
        assert miss_rate_finite(c, n, K, S_REGION, 1e7) == pytest.approx(
            miss_rate_inf(c, n, K, S_REGION), rel=1e-6)
    assert miss_rate_finite(0.03, 90, K, S_REGION, 0) == pytest.approx(1 / S_REGION)


def test_segment_form_is_the_closed_form_for_a_constant_rate():
    for c, n, _m1, _minf in ROWS:
        segs = [(1.0, (1 - c) ** n, K)] + [
            (c, c * (1 - c) ** k, K) for k in range(1, n)]
        m, dup = segment_miss_rate(segs, S_REGION)
        assert m == pytest.approx(miss_rate_inf(c, n, K, S_REGION), rel=1e-12)
        assert dup == pytest.approx(1 - c, rel=1e-9)
    assert segment_miss_rate([], S_REGION) == (0.0, 0.0)
    assert segment_miss_rate([(1.0, 0.0, K)], S_REGION) == (0.0, 0.0)


# --- Reads per chunk and the ceilings ------------------------------------------

INGEST_ROWS = [
    # n, m_inf, L, G_disk in GB/s (DCI-053 section 5: Q = 3000, c = nu = 0.03, b = 13)
    (1, 0.00179, 0.00353, 6.96),
    (7, 0.00211, 0.00415, 5.92),
    (30, 0.00313, 0.00613, 4.01),
    (90, 0.00380, 0.00744, 3.30),
]


def test_ingest_table_from_the_spec():
    f = bloom_fpr(13)
    assert f == pytest.approx(0.0019, abs=0.0001)
    for n, minf, reads, gdisk in INGEST_ROWS:
        m = miss_rate_inf(0.03, n, K, S_REGION)
        L = io_per_chunk(0.03, f, m)
        assert m == pytest.approx(minf, abs=6e-6)
        assert L == pytest.approx(reads, abs=1.5e-5)
        disk, write, cpu, limit, rate = ingest_ceilings(
            reads_per_chunk=L, chunk_bytes=8192, random_iops=3000,
            seq_write_bytes_per_s=1e12, novel_physical_per_logical=0.03,
            cpu_bytes_per_s=1e12,
        )
        # 1% tolerance: the table prints three significant figures.
        assert disk / 1e9 == pytest.approx(gdisk, rel=0.01)
        assert limit == "disk" and rate == disk
    # The headline: the disk ceiling more than halves in 90 days, RAM unchanged.
    assert INGEST_ROWS[0][3] / INGEST_ROWS[-1][3] > 2.0


def test_reads_per_chunk_limits():
    # All novel: only false positives reach disk. All duplicate: two reads a miss.
    assert io_per_chunk(1.0, 0.02, 0.5) == pytest.approx(0.02)
    assert io_per_chunk(0.0, 0.02, 0.004) == pytest.approx(0.008)
    assert io_per_chunk(0.0, 1.0, 0.0) == 0.0
    # Hand calculation: 0.25 x 0.1 + 0.75 x 2 x 0.01 = 0.04.
    assert io_per_chunk(0.25, 0.1, 0.01) == pytest.approx(0.04)


def test_a_first_full_drops_under_1_gb_s_only_below_about_8_bits_per_chunk():
    """The real 'index outgrows RAM' knee: with every chunk novel,
    G_disk = Q S / f. On 3000 IOPS it crosses 1 GB/s at f = 2.46%, which the
    best filter reaches at 7.7 bits per chunk."""
    def first_full(bits):
        disk, *_ = ingest_ceilings(
            reads_per_chunk=io_per_chunk(1.0, bloom_fpr(bits), 0.0), chunk_bytes=8192,
            random_iops=3000, seq_write_bytes_per_s=1e15,
            novel_physical_per_logical=1.0, cpu_bytes_per_s=1e15)
        return disk / 1e9
    assert first_full(13) > 10
    assert first_full(8) > 1.0 > first_full(7.5)
    assert 3000 * 8192 / 1e9 / 0.0246 == pytest.approx(1.0, rel=0.01)


def test_ceilings_pick_the_lowest_and_name_it():
    kw = dict(chunk_bytes=8192.0, random_iops=1000.0)
    disk, write, cpu, limit, rate = ingest_ceilings(
        reads_per_chunk=0.0, seq_write_bytes_per_s=1e9,
        novel_physical_per_logical=0.0, cpu_bytes_per_s=5e9, **kw)
    assert (disk, write, limit, rate) == (None, None, "cpu", 5e9)
    _, write, _, limit, rate = ingest_ceilings(
        reads_per_chunk=0.0, seq_write_bytes_per_s=1e9,
        novel_physical_per_logical=0.5, cpu_bytes_per_s=5e9, **kw)
    assert (write, limit, rate) == (2e9, "write", 2e9)
    disk, _, _, limit, rate = ingest_ceilings(
        reads_per_chunk=0.01, seq_write_bytes_per_s=1e9,
        novel_physical_per_logical=0.5, cpu_bytes_per_s=5e9, **kw)
    assert disk == pytest.approx(819.2e6) and limit == "disk" and rate == disk


# --- Restore (TI-091) --------------------------------------------------------

#: A DD3410 as estimated: 12 drives, 10 ms a seek, 200 MB/s, 4 MiB containers.
DD3410 = dict(
    chunk_bytes=8192.0, container_bytes=4 * 1024 * 1024, data_drives=12,
    random_iops=100.0, seq_read_bytes_per_s=200e6, cpu_bytes_per_s=20.7e12 / 3600,
)


def test_restore_matches_the_hand_calculation():
    # 870 chunks a container (512 x 1.7) on the first full.
    loads, per_load, disk, rate = restore_ceiling(1 / 870.4, **DD3410)
    assert loads == pytest.approx(12 / (0.010 + 4 * 1024 * 1024 / 200e6))
    assert loads == pytest.approx(387, abs=1)
    assert per_load == pytest.approx(870.4 * 8192)
    assert rate == disk == pytest.approx(2.76e9, rel=0.01)


def test_restore_halves_when_each_load_returns_half_as_much():
    fresh = restore_ceiling(1 / 800, **DD3410)[3]
    assert restore_ceiling(1 / 400, **DD3410)[3] == pytest.approx(fresh / 2)


def test_restore_is_capped_by_the_appliance():
    many = {**DD3410, "data_drives": 1000}
    _loads, _per, disk, rate = restore_ceiling(1 / 870, **many)
    assert disk > rate == many["cpu_bytes_per_s"]


def test_restore_of_nothing_has_no_disk_ceiling():
    assert restore_ceiling(0.0, **DD3410)[2] is None
