"""DCI-278: the drive positioning model and the RAID 6 chunk-read model.

Closed forms are checked against the simulation and against first principles
here; the comparison with the independent implementation in
``tools/hdd_stripe_tables.py`` is in ``PhysicsME5/backend/tests/test_hdd_model.py``.
"""

from __future__ import annotations

import math

import pytest

from twinkit import hdd
from twinkit.hdd import (
    EXOS_X20_CLASS as D,
    KIB,
    MIB,
    SPEC_SCRATCH,
    Rng,
    StripeSet,
    chunk_parts,
    chunk_read_estimate,
    chunk_read_mbs,
    chunk_shape,
    fit_power_law,
    iops_qd1,
    mean_seek_ms,
    mean_seek_uniform_stroke_ms,
    random_iops,
    revolution_ms,
    seek_ms,
    streaming_mbs,
    stroke,
)
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure_and_draws_no_python_random():
    assert_engine_is_pure(hdd, also_ban=("random",))


def test_the_generator_is_uniform_and_seeded():
    a = [Rng(7).next() for _ in range(3)]
    assert a == [Rng(7).next() for _ in range(3)]
    r = Rng(1)
    xs = [r.next() for _ in range(20000)]
    assert all(0.0 <= x < 1.0 for x in xs)
    assert abs(sum(xs) / len(xs) - 0.5) < 0.01
    assert abs(sum(x * x for x in xs) / len(xs) - 1 / 3) < 0.01


def test_one_revolution_and_the_seek_curve():
    assert revolution_ms(D) == pytest.approx(8.3333, abs=1e-4)
    assert seek_ms(D, 0.0) == 0.0
    assert seek_ms(D, 1.0) == D.t_full_ms
    assert seek_ms(D, 0.25) == pytest.approx(0.5 + 15.5 * 0.5)


def test_uniform_stroke_mean_seek_is_the_specs_eight_fifteenths():
    assert mean_seek_uniform_stroke_ms(D) == pytest.approx(0.5 + 15.5 * 8 / 15)
    assert mean_seek_uniform_stroke_ms(D) == pytest.approx(8.77, abs=0.005)


def test_mean_seek_over_random_bytes_matches_a_monte_carlo():
    """The closed form is for positions uniform over bytes, which crowd the
    outer tracks: 8.63 ms, not the 8.77 ms of a uniform arm."""
    assert mean_seek_ms(D) == pytest.approx(8.6345, abs=1e-3)
    r = Rng(3)
    n = 200000
    mc = sum(seek_ms(D, abs(stroke(D, r.next()) - stroke(D, r.next()))) for _ in range(n)) / n
    assert mc == pytest.approx(mean_seek_ms(D), rel=0.005)
    assert mean_seek_ms(D) < mean_seek_uniform_stroke_ms(D)


def test_with_no_zoning_the_two_mean_seeks_coincide():
    flat = hdd.DriveSpec(7200, 0.5, 16.0, 0.999999, 285.0, 20 * 10**12, "test", ())
    assert mean_seek_ms(flat) == pytest.approx(mean_seek_uniform_stroke_ms(flat), rel=1e-5)


def test_streaming_mean_is_the_harmonic_mean_of_the_zoned_rate():
    n = 20000
    harmonic = 1.0 / (sum(1.0 / streaming_mbs(D, (i + 0.5) / n) for i in range(n)) / n)
    assert streaming_mbs(D) == pytest.approx(harmonic, rel=1e-6)
    assert streaming_mbs(D) == pytest.approx(206.625)
    assert streaming_mbs(D, 0.0) == 285.0
    assert streaming_mbs(D, 1.0) == pytest.approx(128.25)
    # The spec's scratch drive: 270 / 196 / 122 MB/s.
    assert streaming_mbs(SPEC_SCRATCH) == pytest.approx(195.75)
    assert streaming_mbs(SPEC_SCRATCH, 1.0) == pytest.approx(121.5)


def test_queue_depth_one_matches_seek_plus_half_a_turn():
    closed = iops_qd1(D, 4 * KIB)
    assert closed == pytest.approx(78.0, abs=0.05)
    assert random_iops(D, 4 * KIB, 1) == pytest.approx(closed, rel=0.02)


def test_iops_grow_with_queue_depth_and_shrink_with_size():
    by_size = {}
    for size in (4 * KIB, MIB):
        series = [random_iops(D, size, q, requests=6000, warmup=600) for q in (1, 2, 4, 8, 16, 32)]
        assert series == sorted(series)
        by_size[size] = series
    assert all(a > b for a, b in zip(by_size[4 * KIB], by_size[MIB]))


def test_the_platter_keeps_turning_while_the_drive_is_idle():
    """The wait is a function of the clock: the same request from the same
    arm costs a different wait a quarter turn later."""
    rev = revolution_ms(D)
    req = [(0.5, 0.25, 0.0, 0)]
    _, p0 = hdd._pick(D.t_min_ms, D.t_full_ms - D.t_min_ms, rev, 0.0, 0.0, 0.5, req)
    _, p1 = hdd._pick(D.t_min_ms, D.t_full_ms - D.t_min_ms, rev, 0.0, rev / 8, 0.5, req)
    assert p0 == pytest.approx(rev / 4)
    assert p1 == pytest.approx(rev / 8)


def test_power_law_fit_recovers_an_exact_power_law():
    y1, a, worst = fit_power_law([(q, 70.0 * q ** 0.25) for q in (1, 2, 4, 8)])
    assert (y1, a) == (70.0, pytest.approx(0.25))
    assert worst < 1e-12


# --- Layout -------------------------------------------------------------------

def test_a_healthy_chunk_is_one_span_per_drive_covering_its_bytes():
    s = StripeSet(D, 12, 2, 64 * KIB)
    r = Rng(5)
    for _ in range(200):
        start = int(r.next() * 10**12)
        size = 1 + int(r.next() * 6 * MIB)
        parts = chunk_parts(s, start, size)
        assert len({p.drive for p in parts}) == len(parts)
        # Spans cover the chunk and at most the parity strips passed over.
        total = sum(p.span for p in parts)
        rows = (start + size - 1) // (64 * KIB * 10) - start // (64 * KIB * 10) + 1
        assert size <= total <= size + 2 * rows * 64 * KIB


def test_parity_rotates_and_a_row_holds_ten_data_strips():
    for row in range(24):
        p, q = hdd._row_layout(12, row)
        assert q == (p + 1) % 12
    assert {hdd._row_layout(12, r)[0] for r in range(12)} == set(range(12))
    # One whole row read from its first data byte touches the ten data drives.
    s = StripeSet(D, 12, 2, MIB)
    parts = chunk_parts(s, 0, 10 * MIB)
    p, q = hdd._row_layout(12, 0)
    assert sorted(x.drive for x in parts) == sorted(set(range(12)) - {p, q})
    assert all(x.span == MIB for x in parts)


def test_small_strips_spread_a_chunk_over_every_drive():
    """The spec says ten; with rotating parity a 2 MiB chunk in 64 KiB strips
    covers 33 strips over four rows and lands on all twelve."""
    assert chunk_shape(StripeSet(D, 12, 2, 64 * KIB), 2 * MIB)[0] == pytest.approx(12.0)
    touched, span = chunk_shape(StripeSet(D, 12, 2, MIB), 2 * MIB)
    assert touched == pytest.approx(3.0, abs=0.03)
    assert span == pytest.approx(2 * MIB / touched, rel=0.02)


def test_a_failed_drive_makes_the_survivors_read_whole_strips():
    healthy = StripeSet(D, 12, 2, MIB)
    one = StripeSet(D, 12, 2, MIB, 1)
    two = StripeSet(D, 12, 2, MIB, 2)
    h, _ = chunk_shape(healthy, 2 * MIB)
    a, _ = chunk_shape(one, 2 * MIB)
    b, _ = chunk_shape(two, 2 * MIB)
    assert h < a < b
    for s in (one, two):
        for start in range(0, 40 * MIB, 777777):
            assert all(p.drive >= s.failed_drives for p in chunk_parts(s, start, 2 * MIB))
    with pytest.raises(ValueError):
        chunk_parts(StripeSet(D, 12, 2, MIB, 3), 0, MIB)


# --- Chunk reads ----------------------------------------------------------------

Q = dict(chunks=1500, warmup=300)


def test_chunk_reads_are_deterministic_and_seeded():
    s = StripeSet(D, 12, 2, 64 * KIB)
    assert chunk_read_mbs(s, 2 * MIB, 4, 1, **Q) == chunk_read_mbs(s, 2 * MIB, 4, 1, **Q)
    assert chunk_read_mbs(s, 2 * MIB, 4, 1, **Q) != chunk_read_mbs(s, 2 * MIB, 4, 2, **Q)


def test_one_reader_on_small_strips_is_seek_plus_the_slowest_of_twelve_waits():
    """Limit one. Every chunk moves all twelve arms to the same rows, so the
    seek is shared and only the rotational waits differ: the slowest of m
    uniform waits is T m / (m + 1)."""
    s = StripeSet(D, 12, 2, 64 * KIB)
    touched, span = chunk_shape(s, 2 * MIB)
    latency = (mean_seek_ms(D) + revolution_ms(D) * touched / (touched + 1)
               + span / hdd.MB / streaming_mbs(D) * 1000)
    expected = 2 * MIB / hdd.MB / latency * 1000
    assert chunk_read_mbs(s, 2 * MIB, 1, **Q) == pytest.approx(expected, rel=0.03)


def test_many_readers_on_whole_strip_chunks_approach_the_queued_drive_rate():
    """Limit two. A strip-aligned chunk no larger than a strip is one read on
    one drive, so with many readers the set is twelve drives each serving
    strip-sized random reads at its queued rate."""
    s = StripeSet(D, 12, 2, MIB)
    readers = 96
    sim = chunk_read_mbs(s, 64 * KIB, readers, **Q)
    per_drive = random_iops(D, 64 * KIB, readers // 12, requests=6000, warmup=600)
    assert sim == pytest.approx(12 * per_drive * 64 * KIB / hdd.MB, rel=0.08)


def test_the_specs_headline_point_and_the_crossover():
    small = StripeSet(SPEC_SCRATCH, 12, 2, 64 * KIB)
    big = StripeSet(SPEC_SCRATCH, 12, 2, MIB)
    # 2 MiB chunks, 64 KiB strips, 16 readers: the spec's 236 MB/s.
    assert chunk_read_mbs(small, 2 * MIB, 16, **Q) == pytest.approx(236, rel=0.10)
    # One reader: small strips win. Four readers: large strips win.
    assert chunk_read_mbs(small, 2 * MIB, 1, **Q) > chunk_read_mbs(big, 2 * MIB, 1, **Q)
    assert chunk_read_mbs(big, 2 * MIB, 4, **Q) > chunk_read_mbs(small, 2 * MIB, 4, **Q)
    # Enough readers: more than double.
    assert chunk_read_mbs(big, 2 * MIB, 16, **Q) > 2 * chunk_read_mbs(small, 2 * MIB, 16, **Q)


def test_degraded_reads_are_slower():
    for strip in (64 * KIB, MIB):
        rates = [chunk_read_mbs(StripeSet(D, 12, 2, strip, f), 2 * MIB, 16, **Q)
                 for f in (0, 1, 2)]
        assert rates[0] > rates[1] > rates[2] * 0.995
    # Large strips lose far more: the rebuild reads drives the chunk had skipped.
    big = [chunk_read_mbs(StripeSet(D, 12, 2, MIB, f), 2 * MIB, 16, **Q) for f in (0, 1)]
    assert big[1] < 0.7 * big[0]


def test_the_closed_form_is_close_at_one_reader_and_never_far_below():
    for strip in (64 * KIB, MIB):
        s = StripeSet(D, 12, 2, strip)
        for readers in (1, 16):
            est = chunk_read_estimate(s, 2 * MIB, readers, 0.266)
            sim = chunk_read_mbs(s, 2 * MIB, readers, **Q)
            assert est["estimate_mbs"] > 0.95 * sim
            if readers == 1:
                assert est["estimate_mbs"] == pytest.approx(sim, rel=0.04)
            assert math.isclose(est["estimate_mbs"],
                                min(est["reader_limit_mbs"], est["drive_limit_mbs"]))
