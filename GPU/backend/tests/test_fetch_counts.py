"""DCI-014: operand fetch counts, replayed from the trace.

A Python mirror of `frontend/src/fetchCounts.ts`: a tile pair (tileRow,
tileCol, kTile) is fetched whenever a load or compute state carries a pair
different from the last one counted. Serial runs count it at its LOAD state;
double-buffered runs, whose later loads overlap compute and have no state of
their own, count it at its first compute state. The checks: every element's
count matches the closed form, the bytes those fetches imply equal the bytes
spec_04 charges, and double buffering changes when, not how often.
No wire change: the counts are derived in the browser from the existing trace.
"""

from __future__ import annotations

import math

import pytest

from app.engine import analyze, effective_tile_size, resolve_dims, simulate
from app.models import DTYPE_BITS, Workload
from app.profiles import GENERIC_128


def fetch_events(trace):
    out, last = [], None
    for s in trace:
        if s.phase not in ("load", "compute") or s.k_tile is None:
            continue
        key = (s.tile_row, s.tile_col, s.k_tile)
        if key != last:
            out.append(s)
            last = key
    return out


def replay(trace, m, k, n, t, upto=None):
    a = [[0] * k for _ in range(m)]
    b = [[0] * n for _ in range(k)]
    pairs = []
    for s in fetch_events(trace if upto is None else trace[: upto + 1]):
        r0, r1 = s.tile_row * t, min(s.tile_row * t + t, m)
        c0, c1 = s.tile_col * t, min(s.tile_col * t + t, n)
        k0, k1 = s.k_tile * t, min(s.k_tile * t + t, k)
        for i in range(r0, r1):
            for kk in range(k0, k1):
                a[i][kk] += 1
        for kk in range(k0, k1):
            for j in range(c0, c1):
                b[kk][j] += 1
        pairs.append((r1 - r0, c1 - c0, k1 - k0))
    return a, b, pairs


def run(**kw):
    w = Workload(**kw)
    m, k, n = resolve_dims(w)
    t = effective_tile_size(max(m, k, n), w.tile_size)
    return w, simulate(GENERIC_128, w), (m, k, n, t)


CASES = [
    dict(N=8, tile_size=0),  # one tile
    dict(N=8, tile_size=8),
    dict(N=8, tile_size=4),
    dict(N=8, tile_size=2),
    dict(N=8, tile_size=1),
    dict(N=7, tile_size=3),  # ragged: 3 + 3 + 1
    dict(N=9, tile_size=4),  # ragged: 4 + 4 + 1
    dict(N=6, M=5, K=7, tile_size=3),  # rectangular and ragged (spec_22)
    dict(N=4, M=8, K=3, tile_size=2),
]


@pytest.mark.parametrize("double_buffer", [False, True])
@pytest.mark.parametrize("kw", CASES)
def test_counts_match_the_closed_form(kw, double_buffer):
    _, trace, (m, k, n, t) = run(**kw, double_buffer=double_buffer)
    a, b, _ = replay(trace, m, k, n, t)
    # Each A element serves every column tile of C; each B element every row tile.
    assert all(c == math.ceil(n / t) for row in a for c in row)
    assert all(c == math.ceil(m / t) for row in b for c in row)


def test_one_tile_fetches_every_element_once():
    _, trace, (m, k, n, t) = run(N=8, tile_size=0)
    a, b, _ = replay(trace, m, k, n, t)
    assert {c for row in a + b for c in row} == {1}


def test_dividing_tile_fetches_n_over_t():
    _, trace, (m, k, n, t) = run(N=8, tile_size=2)
    a, b, _ = replay(trace, m, k, n, t)
    assert {c for row in a + b for c in row} == {4}


@pytest.mark.parametrize("dtype", ["fp32", "fp16", "fp8", "fp4"])
@pytest.mark.parametrize("double_buffer", [False, True])
@pytest.mark.parametrize("kw", CASES)
def test_fetched_bytes_equal_the_bytes_spec04_charges(kw, double_buffer, dtype):
    w, trace, (m, k, n, t) = run(**kw, double_buffer=double_buffer, dtype=dtype)
    a, b, pairs = replay(trace, m, k, n, t)
    bits = DTYPE_BITS[dtype]
    # Per load, spec_04 rounds the pair's bits up to whole bytes.
    per_load = sum(math.ceil((r * kk + kk * c) * bits / 8) for r, c, kk in pairs)
    assert per_load == analyze(GENERIC_128, w).bytes_moved
    if bits % 8 == 0:
        elements = sum(map(sum, a)) + sum(map(sum, b))
        assert elements * bits // 8 == analyze(GENERIC_128, w).bytes_moved


@pytest.mark.parametrize("kw", CASES)
def test_double_buffering_changes_when_not_how_often(kw):
    _, serial, dims = run(**kw, double_buffer=False)
    _, piped, _ = run(**kw, double_buffer=True)
    assert replay(serial, *dims)[:2] == replay(piped, *dims)[:2]
    # The pipelined run counts every pair but the first at a compute state.
    ev = fetch_events(piped)
    assert ev[0].phase == "load"
    assert all(s.phase == "compute" for s in ev[1:])


@pytest.mark.parametrize("double_buffer", [False, True])
def test_counts_never_decrease_as_the_cursor_moves(double_buffer):
    _, trace, (m, k, n, t) = run(N=6, tile_size=2, double_buffer=double_buffer)
    prev = None
    for cur in range(len(trace)):
        a, b, _ = replay(trace, m, k, n, t, upto=cur)
        flat = [c for row in a + b for c in row]
        if prev is not None:
            assert all(x >= y for x, y in zip(flat, prev))
        prev = flat
    assert replay(trace, m, k, n, t, upto=0)[0] == [[0] * k for _ in range(m)]
