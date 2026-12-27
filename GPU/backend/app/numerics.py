"""DCI-388: what the accumulator's format does to a matmul's numbers.

The engine counts multiply-adds and bytes; it has never computed in a format.
This module replays a trace's own order of additions with correctly rounded
arithmetic (round to nearest, ties to even) in a chosen input format and a
chosen accumulator format, and reports what the C panel would really hold.

Pure like the engine: plain data in, plain data out. It reads a trace and
never changes one. Model, assumptions and what would falsify them:
GPU/spec_34_accumulator_numerics.md. A second implementation that shares no
code with this file is tools/accumulator_tables.py (exact rationals, its own
loops); tests/test_numerics.py compares the two.

Nothing here is a statement about a product. The formats are the IEEE 754
binary32 and binary16 layouts and the bfloat16 layout, written from memory
and checked in the tests against the C library (struct's 'f' and 'e').
Whether a given machine sums an MMA step's products in a wider format before
it adds them to the accumulator is hardware-specific and is not claimed:
`chunk_sum` is a modelling switch.
"""

from __future__ import annotations

import hashlib
import math
import struct
from fractions import Fraction
from typing import Sequence

# name -> (significand bits p, smallest normal exponent, largest exponent),
# for a value written 1.f x 2^e.
FORMATS: dict[str, tuple[int, int, int]] = {
    "fp32": (24, -126, 127),
    "fp16": (11, -14, 15),
    "bf16": (8, -126, 127),
}

INF = math.inf


def unit_roundoff(fmt: str) -> float:
    """u = 2^-p: the largest relative error of one rounding."""
    return 2.0 ** -FORMATS[fmt][0]


def largest_finite(fmt: str) -> float:
    p, _, emax = FORMATS[fmt]
    return (2.0 - 2.0 ** (1 - p)) * 2.0 ** emax


def integers_exact_to(fmt: str) -> int:
    """Every integer up to 2^p is a value of the format; 2^p + 1 is not."""
    return 2 ** FORMATS[fmt][0]


def _quantum_exp(x: float, fmt: str) -> int:
    """Exponent q of the format's spacing 2^q around a finite nonzero x."""
    p, emin, _ = FORMATS[fmt]
    # frexp: |x| = m 2^e with 0.5 <= m < 1, so |x| is in [2^(e-1), 2^e).
    return max(math.frexp(x)[1] - 1, emin) - (p - 1)


def round_to(x: float, fmt: str, tail: float = 0.0) -> float:
    """x rounded to the format: to nearest, ties to even, overflow to
    infinity (the IEEE rule: round as if the exponent were unbounded, then
    compare with the largest finite value).

    `tail` is for sums: when x is itself a rounded double (x + tail is the
    true value, |tail| at most half x's last place), it breaks what would
    otherwise look like a tie. See add().
    """
    if x == 0.0 or x != x or x in (INF, -INF):
        return x
    q = _quantum_exp(x, fmt)
    scaled = math.ldexp(x, -q)  # exact: a power-of-two scaling
    low = math.floor(scaled)
    frac = scaled - low  # exact: |scaled| < 2^53 whenever frac != 0
    if frac > 0.5 or (frac == 0.5 and (tail > 0.0 or (tail == 0.0 and low % 2))):
        low += 1
    out = math.ldexp(low, q)
    if abs(out) > largest_finite(fmt):
        return math.copysign(INF, x)
    return out


def add(s: float, x: float, fmt: str) -> float:
    """fl_fmt(s + x), correctly rounded for any two doubles.

    The double sum r = s + x may itself be rounded. Knuth's two-sum recovers
    the part that was lost, exactly, and it is consulted only where it can
    matter: when r lands exactly halfway between two values of the format.
    Rounding s + x to double and then to a 16-bit format without this is the
    double-rounding mistake."""
    r = s + x
    if r in (INF, -INF) or r != r:
        return r
    bv = r - s
    tail = (s - (r - bv)) + (x - bv)
    return round_to(r, fmt, tail)


def spacing(x: float, fmt: str) -> float:
    """Distance between neighbouring values of the format around x."""
    return 2.0 ** _quantum_exp(x, fmt) if x else 0.0


def stall_from(fmt: str, term: float) -> float:
    """The smallest power of two from which a positive term of this size is
    always rounded away: term < spacing / 2. (At term = spacing / 2 the sum
    sits on a tie and moves on every second value.)"""
    e = _quantum_exp(term, fmt) - 2  # well below
    p = FORMATS[fmt][0]
    while not term < 2.0 ** (e - p + 1) / 2:
        e += 1
    return 2.0 ** e


# --- orders of summation -------------------------------------------------------

def sum_running(xs: Sequence[float], acc: str) -> tuple[float, int]:
    """s <- fl_acc(s + x) in order; also the additions of a nonzero term
    that left s unchanged."""
    s, stalled = 0.0, 0
    for x in xs:
        nxt = add(s, x, acc)
        if nxt == s and x != 0.0:
            stalled += 1
        s = nxt
    return s, stalled


def sum_blocked(xs: Sequence[float], acc: str, block: int, inner: str = "fp32") -> float:
    """Blocks of `block` terms summed in `inner`, the block sums in `acc`."""
    s = 0.0
    for k0 in range(0, len(xs), block):
        part = 0.0
        for x in xs[k0:k0 + block]:
            part = add(part, x, inner)
        s = add(s, part, acc)
    return s


def split_bounds(k: int, workers: int) -> list[tuple[int, int]]:
    """Contiguous shares of K for split-K, as even as integers allow."""
    return [(k * w // workers, k * (w + 1) // workers) for w in range(workers)]


def sum_split(xs: Sequence[float], acc: str, workers: int) -> float:
    """Split-K: `workers` running sums in `acc` over contiguous shares, the
    partial sums then added in fp32, in order."""
    total = 0.0
    for k0, k1 in split_bounds(len(xs), workers):
        total = add(total, sum_running(xs[k0:k1], acc)[0], "fp32")
    return total


# --- bounds (worst case, on |computed - exact| / sum|x|) -----------------------

def gamma(n: int, fmt: str) -> float | None:
    """n u / (1 - n u); None when n u >= 1 and the bound says nothing."""
    nu = n * unit_roundoff(fmt)
    return nu / (1.0 - nu) if nu < 1.0 else None


def roundings(terms: int, fmt: str, terms_fit: bool) -> int:
    """Additions that can round when `terms` values are added to zero in
    order. The first, 0 + x, is exact only if x is already a value of the
    format, which is the textbook case (n - 1). A product formed in fp32 and
    added to a 16-bit accumulator is not, so there all n round."""
    return terms - 1 if terms_fit else terms


def bound_running(k: int, acc: str) -> float | None:
    """gamma over the additions that can round: K - 1 for an fp32
    accumulator (it holds the products), K for a narrower one."""
    return gamma(roundings(k, acc, acc == "fp32"), acc)


def bound_blocked(k: int, acc: str, block: int, inner: str) -> float | None:
    """(1 + gamma_inner)(1 + gamma_acc) - 1: each block sum carries the inner
    bound, and the outer sum of the computed block sums carries its own on
    top. The inner sums hold their terms only in fp32; the outer sum holds
    the block sums only when the blocks were summed in its own format."""
    blocks = -(-k // block)
    gi = gamma(roundings(min(block, k), inner, inner == "fp32"), inner)
    go = gamma(roundings(blocks, acc, inner == acc), acc)
    if gi is None or go is None:
        return None
    return (1.0 + gi) * (1.0 + go) - 1.0


# --- replay of a trace ---------------------------------------------------------

def _exact(x: float):
    return int(x) if x == int(x) else Fraction(x)


def _rel(computed: float, exact, mag) -> float:
    if not mag:
        return 0.0
    if computed in (INF, -INF) or computed != computed:
        return INF
    if isinstance(exact, int) and computed == int(computed):
        return abs(int(computed) - exact) / mag if isinstance(mag, int) else float(
            abs(int(computed) - exact) / mag)
    return float(abs(Fraction(computed) - exact) / mag)


def digest(matrix: Sequence[Sequence[float]]) -> str:
    """A fingerprint of a matrix's bits, for "same answer" identities."""
    h = hashlib.sha256()
    for row in matrix:
        h.update(struct.pack(f"<{len(row)}d", *row))
    return h.hexdigest()


def replay(
    trace: Sequence,
    a: Sequence[Sequence[float]],
    b: Sequence[Sequence[float]],
    tile: int,
    fmt_in: str,
    fmt_acc: str,
    chunk_sum: bool = False,
) -> dict:
    """Replay a single-die matmul trace with rounded arithmetic.

    One accumulator per C cell. A compute state at tile (tileRow, tileCol)
    with state.k = k and r = ranksPerStep (1 on the scalar path) adds ranks
    [k - r, k) to every cell of that tile, in rank order: one rounded
    addition a rank, or, with chunk_sum, the r products summed in fp32 first
    and one rounded addition for the step.

    Inputs are rounded to fmt_in. A product is formed in fp32 (exact for the
    16-bit formats: two significands of at most 11 bits make at most 22).
    The exact reference is the exact sum of those same products, so the error
    reported is the accumulation's alone.

    Raises ValueError if the trace does not add each cell's ranks in order
    from 0 with none skipped: the replay would then not be the trace's order.
    """
    m_dim, k_dim, n = len(a), len(b), len(b[0])
    ah = [[round_to(float(v), fmt_in) for v in row] for row in a]
    bh = [[round_to(float(v), fmt_in) for v in row] for row in b]
    acc = [[0.0] * n for _ in range(m_dim)]
    exact = [[0] * n for _ in range(m_dim)]
    mag = [[0] * n for _ in range(m_dim)]
    depth = [[0] * n for _ in range(m_dim)]
    err = [[0.0] * n for _ in range(m_dim)]
    wrong = [[False] * n for _ in range(m_dim)]
    partials: list[list[list[float]]] = [[[] for _ in range(n)] for _ in range(m_dim)]
    chunk_ends: list[int] = []
    products_rounded = 0
    max_step_ranks = 1

    out_err: list[float] = []
    out_wrong: list[int] = []
    out_stalled: list[int] = []
    settled_max = 0.0  # over every cell outside the active tile
    active: tuple[int, int] | None = None
    wrong_total = 0
    stalled_total = 0

    for s in trace:
        stalled_now = 0
        if s.phase == "compute" and s.tile_row is not None and s.tile_col is not None:
            if getattr(s, "gpu", None) is not None:
                raise ValueError("the replay reads a single-die trace")
            tile_id = (s.tile_row, s.tile_col)
            r0, c0 = s.tile_row * tile, s.tile_col * tile
            r1, c1 = min(r0 + tile, m_dim), min(c0 + tile, n)
            if tile_id != active:
                # the largest error among the cells this tile will not touch
                settled_max = max(
                    (err[i][j] for i in range(m_dim) for j in range(n)
                     if not (r0 <= i < r1 and c0 <= j < c1)),
                    default=0.0,
                )
                active = tile_id
            ranks = s.ranks_per_step or 1
            k1 = s.k
            k0 = k1 - ranks
            max_step_ranks = max(max_step_ranks, ranks)
            if k0 < 0 or k1 > k_dim:
                raise ValueError(f"state {s.cycle}: ranks [{k0}, {k1}) outside K = {k_dim}")
            if not chunk_ends or (k1 > chunk_ends[-1]):
                chunk_ends.append(k1)
            for i in range(r0, r1):
                arow = ah[i]
                for j in range(c0, c1):
                    if depth[i][j] != k0:
                        raise ValueError(
                            f"state {s.cycle}: C[{i}][{j}] is at rank {depth[i][j]}, "
                            f"the step starts at {k0}: not an in-order sum"
                        )
                    cur = acc[i][j]
                    ex, mg = exact[i][j], mag[i][j]
                    part = 0.0
                    for kk in range(k0, k1):
                        raw = arow[kk] * bh[kk][j]
                        x = round_to(raw, "fp32")
                        if x != raw:
                            products_rounded += 1
                        e = _exact(x)
                        ex += e
                        mg += abs(e)
                        if chunk_sum:
                            part = add(part, x, "fp32")
                        else:
                            nxt = add(cur, x, fmt_acc)
                            if nxt == cur and x != 0.0:
                                stalled_now += 1
                            cur = nxt
                    if chunk_sum:
                        nxt = add(cur, part, fmt_acc)
                        if nxt == cur and part != 0.0:
                            stalled_now += 1
                        cur = nxt
                    acc[i][j], exact[i][j], mag[i][j], depth[i][j] = cur, ex, mg, k1
                    partials[i][j].append(cur)
                    err[i][j] = _rel(cur, ex, mg)
                    is_wrong = cur != ex
                    if is_wrong != wrong[i][j]:
                        wrong_total += 1 if is_wrong else -1
                        wrong[i][j] = is_wrong
            tile_max = max(err[i][j] for i in range(r0, r1) for j in range(c0, c1))
            current_max = max(settled_max, tile_max)
        else:
            current_max = out_err[-1] if out_err else 0.0
        stalled_total += stalled_now
        out_err.append(current_max)
        out_wrong.append(wrong_total)
        out_stalled.append(stalled_now)

    for i in range(m_dim):
        for j in range(n):
            if depth[i][j] != k_dim:
                raise ValueError(f"C[{i}][{j}] stopped at rank {depth[i][j]} of {k_dim}")

    worst = None
    worst_err = 0.0
    for i in range(m_dim):
        for j in range(n):
            if err[i][j] > worst_err:
                worst_err, worst = err[i][j], (i, j)
    c_exact = [[float(v) for v in row] for row in exact]
    return {
        "c_rounded": acc,
        "c_exact": c_exact,
        "partials": partials,
        "chunk_ends": chunk_ends,
        "max_rel_err": out_err,
        "wrong_cells": out_wrong,
        "stalled_adds": out_stalled,
        "wrong_cells_final": wrong_total,
        "stalled_adds_total": stalled_total,
        "worst_rel_err": worst_err,
        "worst_cell": worst,
        "products_rounded": products_rounded,
        "max_step_ranks": max_step_ranks,
        "terms_are_integers": all(isinstance(v, int) for row in exact for v in row)
        and all(v == int(v) for row in ah for v in row)
        and all(v == int(v) for row in bh for v in row),
        "largest_exact": max((abs(float(v)) for row in exact for v in row), default=0.0),
        "inputs": (ah, bh),
        "digest": digest(acc),
    }


def split_k_cells(
    ah: Sequence[Sequence[float]], bh: Sequence[Sequence[float]],
    fmt_acc: str, workers: int,
) -> dict:
    """Split-K on the same operands, off the trace (the engine emits no such
    schedule): per cell, `workers` running sums and an fp32 reduction."""
    m_dim, k_dim, n = len(ah), len(bh), len(bh[0])
    wrong, worst = 0, 0.0
    for i in range(m_dim):
        for j in range(n):
            xs = [round_to(ah[i][k] * bh[k][j], "fp32") for k in range(k_dim)]
            got = sum_split(xs, fmt_acc, workers)
            ex = sum(_exact(x) for x in xs)
            mg = sum(abs(_exact(x)) for x in xs)
            if got != ex:
                wrong += 1
            worst = max(worst, _rel(got, ex, mg))
    return {"workers": workers, "wrong_cells": wrong, "max_rel_err": worst}


# --- a seeded study past the twin's K <= 64 ------------------------------------

STUDY_SEED = 388
STUDY_TRIALS = 12
STUDY_KS = (16, 64, 256, 1024, 4096)
_MASK = (1 << 64) - 1


def _splitmix(state: int) -> tuple[int, float]:
    """One step of SplitMix64 (from memory; the tool states it again and the
    test compares the streams). Returns the new state and a double in [0, 1)
    made of the top 53 bits."""
    state = (state + 0x9E3779B97F4A7C15) & _MASK
    z = state
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
    z ^= z >> 31
    return state, (z >> 11) / 9007199254740992.0


def study_terms(state: int, k: int, centred: bool) -> tuple[int, list[float]]:
    """K products of two draws rounded to bf16: U(0,1) x U(0,1), or
    (2U - 1) x (2U - 1) when centred. A product of two 8-bit significands is
    exact in a double (and in fp32)."""
    xs = []
    for _ in range(k):
        state, u = _splitmix(state)
        state, v = _splitmix(state)
        if centred:
            u, v = 2.0 * u - 1.0, 2.0 * v - 1.0
        xs.append(round_to(u, "bf16") * round_to(v, "bf16"))
    return state, xs


STUDY_VARIANTS = ("fp32Running", "fp16Running", "bf16Running", "fp16Blocked16",
                  "fp16BlockedSqrt", "fp16Chunk16Fp32", "fp16Split16")


def study_variants(xs: Sequence[float]) -> dict[str, float]:
    root = math.isqrt(len(xs))
    return {
        "fp32Running": sum_running(xs, "fp32")[0],
        "fp16Running": sum_running(xs, "fp16")[0],
        "bf16Running": sum_running(xs, "bf16")[0],
        "fp16Blocked16": sum_blocked(xs, "fp16", 16, "fp16"),
        "fp16BlockedSqrt": sum_blocked(xs, "fp16", root, "fp16"),
        "fp16Chunk16Fp32": sum_blocked(xs, "fp16", 16, "fp32"),
        "fp16Split16": sum_split(xs, "fp16", 16),
    }


def study(centred: bool, ks: Sequence[int] = STUDY_KS,
          trials: int = STUDY_TRIALS) -> list[dict]:
    """Mean over the trials of |computed - exact| / sum|x| per order. The
    means are accumulated as exact rationals so the figure does not depend on
    the order the trials are added in."""
    rows = []
    for k in ks:
        state = (STUDY_SEED * 1_000_003 + k * 2 + (1 if centred else 0)) & _MASK
        err = {name: Fraction(0) for name in STUDY_VARIANTS}
        for _ in range(trials):
            state, xs = study_terms(state, k, centred)
            fx = [Fraction(x) for x in xs]
            exact = sum(fx)
            mag = sum(abs(x) for x in fx)
            for name, got in study_variants(xs).items():
                err[name] += abs(Fraction(got) - exact) / mag
        rows.append({"k": k, **{name: float(e / trials) for name, e in err.items()}})
    return rows


def bound_rows(ks: Sequence[int] = (64, 256, 1024, 4096)) -> list[dict]:
    return [
        {
            "k": k,
            "fp16Running": bound_running(k, "fp16"),
            "fp16BlockedSqrt": bound_blocked(k, "fp16", math.isqrt(k), "fp16"),
            "fp16Chunk16Fp32": bound_blocked(k, "fp16", 16, "fp32"),
            "bf16Running": bound_running(k, "bf16"),
            "fp32Running": bound_running(k, "fp32"),
        }
        for k in ks
    ]


# --- stagnation, for terms U x V -----------------------------------------------

def _cdf_uv(t: float) -> float:
    """P(UV < t) for independent U, V ~ U(0, 1): t - t ln t on (0, 1]."""
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return t - t * math.log(t)


def increment(delta: float) -> dict:
    """A sum on a grid of spacing `delta` takes a term x = UV. The term is
    rounded to the nearest multiple of delta (ties have probability zero), so
    the mean step is sum_j j delta P((j - 1/2) delta < x < (j + 1/2) delta)."""
    lost = _cdf_uv(delta / 2)
    mean, j = 0.0, 1
    while (j - 0.5) * delta < 1.0:
        mean += j * delta * (_cdf_uv((j + 0.5) * delta) - _cdf_uv((j - 0.5) * delta))
        j += 1
    return {"spacing": delta, "lost": lost, "mean": mean, "shortfall": 1.0 - mean / 0.25}


def stagnation_rows() -> list[dict]:
    """Per binade of the running sum, for terms UV (mean 1/4)."""
    rows = []
    for fmt in ("fp16", "bf16"):
        p = FORMATS[fmt][0]
        for e in range(p - 5, p + 2):
            rows.append({"acc": fmt, "from": 2.0 ** e, "to": 2.0 ** (e + 1),
                         **increment(2.0 ** (e - p + 1))})
    return rows


def drift(k: int, fmt: str) -> float:
    """Mean-field walk: each term adds the mean step of the binade the sum
    is in. A model of where a typical running sum of UV terms ends, not a
    bound; the study's measured figure is beside it on the page."""
    p = FORMATS[fmt][0]
    cache: dict[int, float] = {}
    s = 0.0
    for _ in range(k):
        e = math.frexp(s)[1] - 1 if s > 0.0 else -60
        if e not in cache:
            delta = 2.0 ** (e - p + 1)
            cache[e] = increment(delta)["mean"] if delta > 1e-6 else 0.25
        s += cache[e]
    return s
