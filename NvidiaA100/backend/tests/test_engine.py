"""The exact arithmetic, the trace invariants and the story's numbers."""

from __future__ import annotations

import itertools
import struct
from fractions import Fraction

import pytest

from app import engine
from app.anatomy import ANATOMY
from app.engine import KS, NS, SIGNS, STEPS, matrices, round_sig, run, significant_bits, simulate
from app.models import MatmulRequest
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PROFILE = TraceProfile(phases=[p for p, *_ in STEPS], anatomy=ANATOMY)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)


def test_deterministic():
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(engine)


@pytest.mark.parametrize("n", [1, 2, 3, 0b1011, 0b10110, 0b10111, 0b11111, 2**24 + 1, 2**24 + 3,
                               -(2**24 + 3), 123456789, -987654321])
def test_round_sig_matches_ieee_fp32_rounding(n):
    """round_sig(n, 24) is what the C library's float32 does to n (struct 'f')."""
    want = struct.unpack("f", struct.pack("f", float(n)))[0]
    assert round_sig(n, 24) == int(want)


def test_round_sig_ties_go_to_even():
    assert round_sig(0b1001, 3) == 0b1000     # 1.001 -> 1.00 (tie, even)
    assert round_sig(0b1011, 3) == 0b1100     # 1.011 -> 1.10 (tie, round up to even)
    assert round_sig(0b1010, 3) == 0b1010     # exact


def test_every_input_is_an_exact_fp32_number():
    for k, s in itertools.product(KS, SIGNS):
        a, b = matrices(k, s)
        for v in [x for row in a for x in row] + [x for row in b for x in row]:
            assert v != 0 and significant_bits(v) <= 24
            assert Fraction(struct.unpack("f", struct.pack("f", v / 2**20))[0]) == Fraction(v, 2**20)


@pytest.mark.parametrize("k,signs", list(itertools.product(KS, SIGNS)))
def test_both_paths_on_every_option(k, signs):
    r = run(MatmulRequest(k=k, signs=signs))
    assert r.products_exact and r.products_checked == 16 * k
    assert 0 < r.fp32_error < r.tf32_error
    assert r.input_change_max <= 2**-11      # round to nearest at 11 bits
    assert r.example.fp32.startswith("1.") and len(r.example.fp32) == 25
    assert len(r.example.tf32) == 12 and len(r.example.dropped) == 13


@pytest.mark.parametrize("n", NS)
def test_time_is_peak_arithmetic(n):
    r = run(MatmulRequest(n=n))
    assert r.speedup == 8
    assert abs(r.fp32_ms - 2 * n**3 / 19.5e12 * 1e3) < 1e-3


def test_the_story():
    t = simulate()
    assert [s.path for s in t] == ["fp32", "fp32"] + ["tf32"] * 5
    assert [s.significand_bits for s in t[:3]] == [24, 24, 11]
    five = t[5]
    assert five.peak_tflops == 156 and round(five.result.error_ratio) == 139
    assert five.label == "13 bits for eight times: 156 against 19.5 TFLOPS, error x 139"


def test_the_example_input_drops_its_last_13_bits():
    r = run(MatmulRequest())
    ex = r.example
    assert ex.fp32[:12] == ex.tf32[:12] or ex.changed_by > 0
    assert ex.fp32[12:] == ex.dropped
