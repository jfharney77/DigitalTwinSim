#!/usr/bin/env python3
"""DCI-388, second implementation: what a narrow accumulator does to a matmul.

Shares no code with ``GPU/backend/app/numerics.py`` and takes a different road
to every number, so an error in one is unlikely to be copied into the other:

* rounding: the backend rounds a Python float with ``frexp``/``ldexp`` and the
  float ``round``; this file keeps every value as an exact
  ``fractions.Fraction`` and rounds the rational to ``p`` significant bits,
  ties to even. No binary floating point is involved until a figure is
  printed, so there is no double rounding to reason about;
* order: the backend replays the engine's own trace, state by state; this file
  never sees a trace. It walks the schedule as GPU/CLAUDE.md states it (output
  tiles, then k-tiles in order, then ranks in order; an MMA step takes up to
  ``mma_k`` ranks and never crosses a k-tile) with its own loops;
* operands: typed here again from the rule in ``app/matrices.py``;
* stagnation: the backend uses the closed form P(UV < t) = t - t ln t; this
  file integrates the rounded increment against the density -ln x by
  Simpson's rule on each rounding cell.

``GPU/backend/tests/test_numerics.py`` compares the two. The derivation and
the deviations from the catalog spec are in
``GPU/spec_34_accumulator_numerics.md``.

Nothing here is a statement about a product. The formats are the IEEE 754
binary16 and binary32 layouts and the bfloat16 layout (binary32's exponent
with an 8-bit significand), from memory; ``tests/test_numerics.py`` checks the
first two against the C library through ``struct``.

    python3 tools/accumulator_tables.py            # the tables in the spec file
    python3 tools/accumulator_tables.py --json     # the same, for the test
"""

from __future__ import annotations

import argparse
import json
from fractions import Fraction
from math import log

# name -> (significand bits p, smallest normal exponent, largest exponent)
FORMATS = {
    "fp32": (24, -126, 127),
    "fp16": (11, -14, 15),
    "bf16": (8, -126, 127),
}

MMA_K = 16  # ranks one MMA step takes on every die that has tensor units
STUDY_SEED = 388
STUDY_TRIALS = 12
STUDY_KS = (16, 64, 256, 1024, 4096)


class Overflow(Exception):
    pass


_TWO: dict[int, Fraction] = {}


def two(e: int) -> Fraction:
    if e not in _TWO:
        _TWO[e] = Fraction(2) ** e
    return _TWO[e]


def floor_log2(x: Fraction) -> int:
    """The e with 2^e <= x < 2^(e+1), exactly, for x > 0."""
    e = x.numerator.bit_length() - x.denominator.bit_length()
    if x < two(e):
        e -= 1
    return e


def spacing(x: Fraction, fmt: str) -> Fraction:
    """Distance between neighbouring values of the format around x > 0."""
    p, emin, _ = FORMATS[fmt]
    return two(max(floor_log2(x), emin) - (p - 1))


def rnd(x: Fraction, fmt: str) -> Fraction:
    """x rounded to the format, to nearest, ties to even."""
    if x == 0:
        return Fraction(0)
    p, _, emax = FORMATS[fmt]
    ax = abs(x)
    q = spacing(ax, fmt)
    r = round(ax / q) * q  # round() on a Fraction is half-to-even
    if r > (2 - two(1 - p)) * two(emax):
        raise Overflow(f"{float(x)} overflows {fmt}")
    return r if x > 0 else -r


def unit_roundoff(fmt: str) -> Fraction:
    return two(-FORMATS[fmt][0])


# --- the orders of summation ---------------------------------------------------

def running(xs: list[Fraction], acc: str) -> tuple[Fraction, int]:
    """s <- fl_acc(s + x), in order. Also counts the additions of a nonzero
    term that left s where it was."""
    s, stalled = Fraction(0), 0
    for x in xs:
        nxt = rnd(s + x, acc)
        if nxt == s and x != 0:
            stalled += 1
        s = nxt
    return s, stalled


def chunk_cuts(k_dim: int, tile: int, chunk: int) -> list[tuple[int, int]]:
    """The rank ranges the compute steps take: k-tiles of `tile` ranks in
    order, each cut into steps of at most `chunk` ranks."""
    cuts = []
    k0 = 0
    while k0 < k_dim:
        k1 = min(k0 + tile, k_dim)
        kk = k0
        while kk < k1:
            step = min(chunk, k1 - kk)
            cuts.append((kk, kk + step))
            kk += step
        k0 = k1
    return cuts


def chunked(xs: list[Fraction], acc: str, cuts: list[tuple[int, int]],
            inner: str = "fp32") -> tuple[Fraction, int]:
    """Each step's ranks are summed in `inner` (in order, every addition
    rounded), and the step's sum is then added to the accumulator in `acc`."""
    s, stalled = Fraction(0), 0
    for k0, k1 in cuts:
        part = Fraction(0)
        for x in xs[k0:k1]:
            part = rnd(part + x, inner)
        nxt = rnd(s + part, acc)
        if nxt == s and part != 0:
            stalled += 1
        s = nxt
    return s, stalled


def blocked(xs: list[Fraction], acc: str, b: int, inner: str) -> Fraction:
    cuts = [(k, min(k + b, len(xs))) for k in range(0, len(xs), b)]
    return chunked(xs, acc, cuts, inner)[0]


def split_k(xs: list[Fraction], acc: str, workers: int) -> Fraction:
    """`workers` running sums in `acc` over contiguous shares of K (as even as
    integers allow: worker w takes ranks [K w / P, K (w + 1) / P), floored), the
    partial sums then added in fp32, in order."""
    k = len(xs)
    total = Fraction(0)
    for w in range(workers):
        part, _ = running(xs[k * w // workers:k * (w + 1) // workers], acc)
        total = rnd(total + part, "fp32")
    return total


# --- the twin's own operands ---------------------------------------------------

def operands(n: int, seed: int = 0, m: int = 0, k: int = 0):
    m, k = m or n, k or n
    a = [[(i + j + seed) % 9 + 1 for j in range(k)] for i in range(m)]
    b = [[(2 * i + j + seed) % 9 + 1 for j in range(n)] for i in range(k)]
    return a, b


def cell_terms(a, b, i: int, j: int, fmt_in: str) -> list[Fraction]:
    """The products a cell adds: inputs rounded to the input format, each
    product then formed in fp32 (exact when both inputs are 16-bit)."""
    return [rnd(rnd(Fraction(a[i][k]), fmt_in) * rnd(Fraction(b[k][j]), fmt_in), "fp32")
            for k in range(len(b))]


def matmul(n: int, acc: str, *, fmt_in: str = "bf16", tile: int = 0,
           chunk: int = 1, chunk_sum: bool = False, seed: int = 0,
           m: int = 0, k: int = 0) -> dict:
    """C on the twin's operands, by the schedule. `chunk` is the ranks per
    compute step (1 on the scalar path, 16 on the tensor path)."""
    a, b = operands(n, seed, m, k)
    m_dim, k_dim = len(a), len(b)
    t = tile if 0 < tile < max(m_dim, k_dim, n) else max(m_dim, k_dim, n)
    cuts = chunk_cuts(k_dim, t, chunk)
    exact = [[0] * n for _ in range(m_dim)]
    got = [[0] * n for _ in range(m_dim)]
    wrong, stalled = 0, 0
    worst = (Fraction(0), None)
    memo: dict[tuple, tuple[Fraction, int]] = {}  # equal term lists, equal sums
    # Output tiles row-major, as the default schedule visits them. The order
    # of tiles cannot matter to a cell (each cell has its own accumulator);
    # the loop is here so the claim is checked, not assumed.
    for r0 in range(0, m_dim, t):
        for c0 in range(0, n, t):
            for i in range(r0, min(r0 + t, m_dim)):
                for j in range(c0, min(c0 + t, n)):
                    xs = cell_terms(a, b, i, j, fmt_in)
                    key = tuple(xs)
                    if key not in memo:
                        # without the switch a step's ranks are added one at
                        # a time, so the cuts do not enter
                        memo[key] = (chunked(xs, acc, cuts) if chunk_sum
                                     else running(xs, acc))
                    s, st = memo[key]
                    e = sum(xs)
                    mag = sum(abs(x) for x in xs)
                    exact[i][j], got[i][j] = e, s
                    stalled += st
                    if s != e:
                        wrong += 1
                    rel = abs(s - e) / mag if mag else Fraction(0)
                    if rel > worst[0]:
                        worst = (rel, (i, j))
    out = {
        "cells": m_dim * n,
        "wrong": wrong,
        "stalledAdds": stalled,
        "worstRelErr": float(worst[0]),
        "worstCell": None,
        "rounded": [[float(v) for v in row] for row in got],
    }
    if worst[1] is not None:
        i, j = worst[1]
        out["worstCell"] = {"i": i, "j": j, "exact": float(exact[i][j]),
                            "rounded": float(got[i][j])}
    return out


def split_cells(n: int, acc: str, workers: int, fmt_in: str = "bf16") -> dict:
    """Split-K on the twin's operands: wrong cells and the worst error."""
    a, b = operands(n)
    wrong, worst = 0, Fraction(0)
    for i in range(n):
        for j in range(n):
            xs = cell_terms(a, b, i, j, fmt_in)
            got, e = split_k(xs, acc, workers), sum(xs)
            wrong += got != e
            worst = max(worst, abs(got - e) / sum(abs(x) for x in xs))
    return {"workers": workers, "wrong": wrong, "worstRelErr": float(worst)}


def twin_table() -> list[dict]:
    rows = []
    for n in (8, 16, 32, 64):
        for acc in ("fp16", "bf16"):
            r = matmul(n, acc)
            r.pop("rounded")
            rows.append({"n": n, "acc": acc, **r})
    return rows


def chunk_table() -> list[dict]:
    """bf16 accumulator on the tensor path (16 ranks a step), with and
    without summing each step's ranks first, by tile size."""
    rows = []
    for n in (16, 32, 64):
        for tile in (0, 32, 16, 8, 4):
            if tile and tile >= n:
                continue
            for chunk_sum in (False, True):
                r = matmul(n, "bf16", tile=tile, chunk=MMA_K, chunk_sum=chunk_sum)
                r.pop("rounded")
                rows.append({"n": n, "tile": tile, "chunkSum": chunk_sum, **r})
    return rows


def first_wrong_n(acc: str) -> dict:
    """The smallest square N at which some cell is wrong, running order."""
    for n in range(2, 65):
        r = matmul(n, acc)
        if r["wrong"]:
            return {"acc": acc, "n": n, "wrong": r["wrong"], "cells": r["cells"]}
    return {"acc": acc, "n": None, "wrong": 0, "cells": 0}


def largest_cell(n: int) -> int:
    a, b = operands(n)
    return max(sum(a[i][k] * b[k][j] for k in range(n))
               for i in range(n) for j in range(n))


# --- seeded study --------------------------------------------------------------

MASK = (1 << 64) - 1


class SplitMix:
    """SplitMix64 (Steele, Lea and Flood's generator, from memory): the study's
    only source of data. u() is the top 53 bits over 2^53, an exact double."""

    def __init__(self, seed: int):
        self.state = seed & MASK

    def u(self) -> Fraction:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        z ^= z >> 31
        return Fraction(z >> 11, 1 << 53)


def study_terms(gen: SplitMix, k: int, centred: bool) -> list[Fraction]:
    """K products of two bf16-rounded draws: U(0,1) x U(0,1), or
    (2U-1) x (2U-1) when centred."""
    xs = []
    for _ in range(k):
        u, v = gen.u(), gen.u()
        if centred:
            u, v = 2 * u - 1, 2 * v - 1
        xs.append(rnd(u, "bf16") * rnd(v, "bf16"))
    return xs


VARIANTS = ("fp32Running", "fp16Running", "bf16Running", "fp16Blocked16",
            "fp16BlockedSqrt", "fp16Chunk16Fp32", "fp16Split16")


def variants(xs: list[Fraction]) -> dict[str, Fraction]:
    k = len(xs)
    root = int(round(k ** 0.5))
    assert root * root == k
    return {
        "fp32Running": running(xs, "fp32")[0],
        "fp16Running": running(xs, "fp16")[0],
        "bf16Running": running(xs, "bf16")[0],
        "fp16Blocked16": blocked(xs, "fp16", 16, "fp16"),
        "fp16BlockedSqrt": blocked(xs, "fp16", root, "fp16"),
        "fp16Chunk16Fp32": blocked(xs, "fp16", 16, "fp32"),
        "fp16Split16": split_k(xs, "fp16", 16),
    }


def study(centred: bool, ks=STUDY_KS, trials: int = STUDY_TRIALS) -> list[dict]:
    """Mean over the trials of |computed - exact| / sum|x|, and the mean of
    computed / exact for the running sums (how low the sum ends)."""
    rows = []
    for k in ks:
        gen = SplitMix(STUDY_SEED * 1_000_003 + k * 2 + (1 if centred else 0))
        err = {name: Fraction(0) for name in VARIANTS}
        for _ in range(trials):
            xs = study_terms(gen, k, centred)
            exact = sum(xs)
            mag = sum(abs(x) for x in xs)
            for name, got in variants(xs).items():
                err[name] += abs(got - exact) / mag
        rows.append({"k": k, **{name: float(e / trials) for name, e in err.items()}})
    return rows


# --- bounds --------------------------------------------------------------------

def gamma(n: int, fmt: str) -> float | None:
    """n u / (1 - n u), or None when n u >= 1 and the bound says nothing."""
    nu = n * unit_roundoff(fmt)
    return float(nu / (1 - nu)) if nu < 1 else None


def bound_running(k: int, acc: str) -> float | None:
    """Higham's bound counts n - 1 additions because the first, 0 + x, is
    exact for an x of the format. The products here are fp32 values, so in a
    16-bit accumulator that first addition rounds too: n additions."""
    return gamma(k - 1 if acc == "fp32" else k, acc)


def bound_blocked(k: int, acc: str, b: int, inner: str) -> float | None:
    """Blocks of b summed in `inner`, the ceil(K/b) block sums in `acc`:
    (1 + g_inner)(1 + g_acc) - 1, each factor a running-sum bound. An
    addition to zero is free only when its operand is a value of the format:
    the products are fp32 values, the block sums are `inner` values."""
    blocks = -(-k // b)
    gi = gamma(min(b, k) - (1 if inner == "fp32" else 0), inner)
    go = gamma(blocks - (1 if inner == acc else 0), acc)
    if gi is None or go is None:
        return None
    return (1 + gi) * (1 + go) - 1


def bound_table() -> list[dict]:
    rows = []
    for k in (64, 256, 1024, 4096):
        root = int(round(k ** 0.5))
        rows.append({
            "k": k,
            "fp16Running": bound_running(k, "fp16"),
            "fp16BlockedSqrt": bound_blocked(k, "fp16", root, "fp16"),
            "fp16Chunk16Fp32": bound_blocked(k, "fp16", 16, "fp32"),
            "bf16Running": bound_running(k, "bf16"),
            "fp32Running": bound_running(k, "fp32"),
        })
    return rows


# --- stagnation ----------------------------------------------------------------

def simpson(f, lo: float, hi: float, n: int = 400) -> float:
    h = (hi - lo) / n
    total = f(lo) + f(hi)
    for i in range(1, n):
        total += f(lo + i * h) * (4 if i % 2 else 2)
    return total * h / 3


def density(x: float) -> float:
    """Density of the product of two independent U(0,1): -ln x on (0, 1)."""
    return -log(x)


def mass(lo: float, hi: float) -> float:
    """P(lo < UV < hi) by quadrature. The density is unbounded at 0, so the
    first cell is taken as 1 minus the rest."""
    lo, hi = max(lo, 0.0), min(hi, 1.0)
    if hi <= lo:
        return 0.0
    if lo == 0.0:
        return 1.0 - simpson(density, hi, 1.0) if hi < 1.0 else 1.0
    return simpson(density, lo, hi)


def increment(delta: float) -> dict:
    """A sum sitting on a grid of spacing `delta` takes a term x = UV: the
    term is rounded to the nearest multiple of delta (ties have probability
    zero). Returns the chance the term vanishes and the mean increment."""
    lost = mass(0.0, delta / 2)
    mean = 0.0
    j = 1
    while (j - 0.5) * delta < 1.0:
        mean += j * delta * mass((j - 0.5) * delta, (j + 0.5) * delta)
        j += 1
    return {"spacing": delta, "lost": lost, "mean": mean, "shortfall": 1 - mean / 0.25}


def stagnation_table() -> list[dict]:
    """Per binade of the running sum, for terms UV (mean 1/4)."""
    rows = []
    for fmt in ("fp16", "bf16"):
        p = FORMATS[fmt][0]
        for e in range(p - 5, p + 2):
            delta = 2.0 ** (e - p + 1)
            rows.append({"acc": fmt, "from": 2.0 ** e, "to": 2.0 ** (e + 1),
                         **increment(delta)})
    return rows


def drift(k: int, fmt: str) -> float:
    """Mean-field walk: each term adds the mean increment of the binade the
    sum is in. A model of the typical end value, not a bound."""
    p = FORMATS[fmt][0]
    cache: dict[int, float] = {}
    s = 0.0
    for _ in range(k):
        e = floor_log2(Fraction(s)) if s > 0 else -60
        if e not in cache:
            delta = 2.0 ** (e - p + 1)
            cache[e] = increment(delta)["mean"] if delta > 1e-6 else 0.25
        s += cache[e]
    return s


def stall_value(fmt: str, term: Fraction) -> Fraction:
    """The smallest power of two from which a positive term of this size is
    always rounded away: term < spacing / 2. (At term = spacing / 2 the sum
    sits on a tie and moves on every second value.)"""
    p = FORMATS[fmt][0]
    e = -200
    while not term < two(e - p + 1) / 2:
        e += 1
    return two(e)


# --- report --------------------------------------------------------------------

def tables() -> dict:
    return {
        "twin": twin_table(),
        "chunk": chunk_table(),
        "firstWrong": [first_wrong_n("fp16"), first_wrong_n("bf16")],
        "largestCell": {str(n): largest_cell(n) for n in (8, 16, 32, 64)},
        "splitTwin": [{"n": n, **split_cells(n, "bf16", w)}
                      for n in (32, 64) for w in (2, 4, 16)],
        "bounds": bound_table(),
        "studyPositive": study(False),
        "studyCentred": study(True),
        "stagnation": stagnation_table(),
        "drift": {f"{fmt}@{k}": drift(k, fmt)
                  for fmt in ("fp16", "bf16") for k in (1024, 4096)},
        "stallValue": {
            "fp16@0.25": float(stall_value("fp16", Fraction(1, 4))),
            "bf16@0.25": float(stall_value("bf16", Fraction(1, 4))),
            "bf16@1": float(stall_value("bf16", Fraction(1))),
            "fp16@1": float(stall_value("fp16", Fraction(1))),
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    t = tables()
    if args.json:
        print(json.dumps(t, indent=1))
        return
    print("Twin operands, running order, inputs exact in every format")
    for r in t["twin"]:
        w = r["worstCell"]
        tail = (f", worst {100 * r['worstRelErr']:.2f} % at C[{w['i']}][{w['j']}]: "
                f"{w['exact']:.0f} -> {w['rounded']:.0f}") if w else ""
        print(f"  N={r['n']:>2} {r['acc']}: {r['wrong']} of {r['cells']} wrong, "
              f"{r['stalledAdds']} stalled adds{tail}")
    print("split-K, bf16, twin operands:", t["splitTwin"])
    print("first wrong N:", t["firstWrong"], "largest cell:", t["largestCell"])
    print("Tensor path, bf16 accumulator, by tile size and the chunk switch")
    for r in t["chunk"]:
        print(f"  N={r['n']:>2} tile={r['tile']:>2} chunkSum={r['chunkSum']!s:<5} "
              f"{r['wrong']} of {r['cells']} wrong, worst {100 * r['worstRelErr']:.3f} %")
    print("Worst-case bounds on |err| / sum|x|")
    for r in t["bounds"]:
        print("  ", r)
    for name in ("studyPositive", "studyCentred"):
        print(name, f"(seed {STUDY_SEED}, {STUDY_TRIALS} trials, mean relative error)")
        for r in t[name]:
            print("  K=%-5d " % r["k"] + "  ".join(f"{v}={r[v]:.2e}" for v in VARIANTS))
    print("Stagnation, terms UV")
    for r in t["stagnation"]:
        print(f"  {r['acc']} sum in [{r['from']:g}, {r['to']:g}): spacing {r['spacing']:g}, "
              f"lost {r['lost']:.3f}, mean step {r['mean']:.4f}, {100 * r['shortfall']:.1f} % low")
    print("drift model:", t["drift"])
    print("stall values:", t["stallValue"])


if __name__ == "__main__":
    main()
