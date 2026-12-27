#!/usr/bin/env python3
"""Independent re-computation of DCI-223's tables (DellCyberDetect).

Written apart from ``DellCyberDetect/backend/app/intermittent.py`` on purpose:
no import from the app, and a different method for each step.

* entropy from the full 256-value distribution;
* the chi-square probability by Simpson integration of the density;
* hypergeometric probabilities in exact rational arithmetic;
* binomial probabilities by recurrence outward from the mode, then
  normalised (no lgamma);
* the file count found by walking from the normal-approximation guess;
* a seeded Monte Carlo (seed 223) that samples blocks and files.

Run it to print the tables:

    python3 tools/cyberdetect_intermittent_tables.py

``DellCyberDetect/backend/tests/test_intermittent.py`` imports it and
compares. Every parameter is an estimate (see the spec file).
"""

from __future__ import annotations

import json
import math
import random
from fractions import Fraction
from functools import lru_cache

BLOCKS = 256
TAU = 330.0
DF = 255
FB = 1e-4
FILES = 100_000
CHURN = 2_000
CHURN_BLOCKS = 16
ALPHA = 1e-3
TARGET = 0.99
SEED = 223
#: Encrypted blocks per file in each column of the sampled table.
COLUMNS = {"one-block": 1, "every-16th": 16, "every-4th": 64, "whole": 256}


def entropy(rho: float) -> float:
    q = [(1 - rho) / 32 + rho / 256] * 32 + [rho / 256] * 224
    return -sum(p * math.log(p, 2) for p in q if p > 0)


def crossing(threshold: float = 7.0) -> float:
    """By scanning, then refining: no bisection."""
    lo, step = 0.0, 0.1
    for _ in range(12):
        while entropy(lo + step) < threshold:
            lo += step
        step /= 10
    return lo


@lru_cache(maxsize=None)
def p_detect() -> float:
    """P(chi-square(255) < 330) by Simpson's rule on the density."""
    half = DF / 2
    norm = -half * math.log(2) - math.lgamma(half)

    def density(x: float) -> float:
        return 0.0 if x <= 0 else math.exp(norm + (half - 1) * math.log(x) - x / 2)

    n = 20_000
    h = TAU / n
    total = density(0) + density(TAU)
    for i in range(1, n):
        total += (4 if i % 2 else 2) * density(i * h)
    return total * h / 3


@lru_cache(maxsize=None)
def p_clean(m: int, fb: float = FB) -> float:
    none = 1.0
    for _ in range(m):
        none *= 1 - fb
    return 1 - none


def hyper(n: int, e: int, m: int) -> list[float]:
    """P(K = k), k = 0..min(e, m), exactly."""
    total = math.comb(n, m)
    return [float(Fraction(math.comb(e, k) * math.comb(n - e, m - k), total)) for k in range(min(e, m) + 1)]


def p_att(e: int, m: int, fb: float = FB) -> float:
    pd = p_detect()
    return 1 - sum(p * (1 - pd) ** k * (1 - fb) ** (m - k) for k, p in enumerate(hyper(BLOCKS, e, m)))


def p_att_anchored_first(m: int, fb: float = FB) -> float:
    """Only block 0 is encrypted and block 0 is always read."""
    return 1 - (1 - p_detect()) * (1 - fb) ** (m - 1)


@lru_cache(maxsize=None)
def binom(n: int, p: float) -> tuple[int, tuple[float, ...]]:
    """(first k, probabilities): the binomial out to where it is negligible."""
    if n == 0 or p <= 0:
        return 0, (1.0,)
    if p >= 1:
        return n, (1.0,)
    mode = min(n, int((n + 1) * p))
    up = [1.0]
    k = mode
    while k < n and up[-1] > 1e-22:
        up.append(up[-1] * (n - k) / (k + 1) * p / (1 - p))
        k += 1
    down = []
    value, k = 1.0, mode
    while k > 0 and value > 1e-22:
        value *= k / (n - k + 1) * (1 - p) / p
        down.append(value)
        k -= 1
    values = down[::-1] + up
    total = math.fsum(values)
    return mode - len(down), tuple(v / total for v in values)


def threshold(n: int, p: float) -> int:
    start, pmf = binom(n, p)
    tail = 0.0
    for i in range(len(pmf) - 1, -1, -1):
        if tail + pmf[i] > ALPHA:
            return start + i + 1
        tail += pmf[i]
    return start


def alarm(clean: int, pc: float, attacked: int, pa: float, j: int) -> float:
    """P(Bin(clean, pc) + Bin(attacked, pa) >= j)."""
    xs, x = binom(clean, pc)
    ys, y = binom(attacked, pa)
    # survival function of X
    surv = [0.0] * (len(x) + 1)
    for i in range(len(x) - 1, -1, -1):
        surv[i] = surv[i + 1] + x[i]
    total = 0.0
    for i, py in enumerate(y):
        need = j - (ys + i) - xs
        total += py * (1.0 if need <= 0 else surv[need] if need < len(surv) else 0.0)
    return total


def files_needed(j: int, pc: float, pa: float, changed: bool, churn: int = CHURN) -> int:
    def reaches(a: int) -> bool:
        clean = churn if changed else FILES - a
        return alarm(clean, pc, a, pa, j) >= TARGET

    base = (churn if changed else FILES) * pc
    gain = pa if changed else pa - pc
    a = max(0, int((j - base) / gain))
    step = max(1, a // 20)
    while not reaches(a):
        a += step
    while step >= 1:
        while a - step >= 0 and reaches(a - step):
            a -= step
        step //= 2
    return a


def sampled(e: int, m: int, fb: float = FB) -> int:
    pc = p_clean(m, fb)
    return files_needed(threshold(FILES, pc), pc, p_att(e, m, fb), False)


def anchored_first(m: int = 8) -> int:
    pc = p_clean(m)
    return files_needed(threshold(FILES, pc), pc, p_att_anchored_first(m), False)


def changed(e: int = 1, fb: float = FB, churn: int = CHURN, blocks: int = CHURN_BLOCKS) -> int:
    pc = p_clean(blocks, fb)
    pa = 1 - (1 - p_detect()) ** e
    return files_needed(threshold(churn, pc), pc, pa, True, churn)


def posterior(counts: list[int], base: float, gain: float) -> list[float]:
    """P(snapshot r dirty): onset change point, ruined fraction log-uniform on
    [1e-6, 1], integrated with Simpson's rule."""
    g = 601
    fs = [10 ** (-6 + 6 * i / (g - 1)) for i in range(g)]
    ws = [(1 if i in (0, g - 1) else 4 if i % 2 else 2) for i in range(g)]
    tot = sum(ws)

    def lp(x: int, lam: float) -> float:
        return x * math.log(lam) - lam - sum(math.log(i) for i in range(2, x + 1))

    def lse(v: list[float]) -> float:
        m = max(v)
        return m + math.log(sum(math.exp(a - m) for a in v))

    facts = {x: sum(math.log(i) for i in range(2, x + 1)) for x in set(counts)}
    dirty = {
        x: lse([math.log(w / tot) + x * math.log(base + gain * f) - (base + gain * f) - facts[x] for f, w in zip(fs, ws)])
        for x in facts
    }
    pri = [0.02, 0.02, 0.02] + [(1 - 0.01 - 0.06) / 4] * 4 + [0.01]
    clean = [lp(x, base) for x in counts]
    logs = [math.log(pri[j]) + sum(clean[:j]) + sum(dirty[x] for x in counts[j:]) for j in range(7)]
    logs.append(math.log(pri[7]) + sum(clean))
    z = lse(logs)
    out, run = [], 0.0
    for v in logs[:-1]:
        run += math.exp(v - z)
        out.append(min(1.0, run))
    return out


# --- Monte Carlo -----------------------------------------------------------------


def mc_p_att(e: int, m: int, trials: int, rng: random.Random, fb: float = FB) -> tuple[float, float]:
    """Sample which blocks are read, then roll each block. (estimate, 99% half
    width)."""
    pd = p_detect()
    hits = 0
    for _ in range(trials):
        for block in rng.sample(range(BLOCKS), m):
            if rng.random() < (pd if block < e else fb):
                hits += 1
                break
    p = hits / trials
    return p, 2.576 * math.sqrt(max(p * (1 - p), 1 / trials) / trials)


def _count(n: int, p: float, rng: random.Random) -> int:
    """A binomial draw by jumping between successes."""
    if p >= 1:
        return n
    if p > 0.5:
        return n - _count(n, 1 - p, rng)
    if p <= 0:
        return 0
    lq = math.log1p(-p)
    i, hits = -1, 0
    while True:
        i += 1 + int(math.log(1 - rng.random()) / lq)
        if i >= n:
            return hits
        hits += 1


def mc_alarm(clean: int, pc: float, attacked: int, pa: float, j: int, trials: int, rng: random.Random) -> tuple[float, float]:
    hits = sum(_count(clean, pc, rng) + _count(attacked, pa, rng) >= j for _ in range(trials))
    p = hits / trials
    return p, 2.576 * math.sqrt(max(p * (1 - p), 1 / trials) / trials)


def tables() -> dict:
    pc8 = p_clean(8)
    return {
        "entropy": [entropy(r) for r in (0, 1 / 256, 1 / 64, 1 / 16, 1 / 4, 1 / 2, 1)],
        "crossing": crossing(),
        "pDetect": p_detect(),
        "thresholds": {m: [threshold(FILES, p_clean(m)), FILES * p_clean(m)] for m in (4, 8, 16, 32, 256)},
        "sampled": {m: [sampled(e, m) for e in COLUMNS.values()] for m in (4, 8, 16, 32, 256)},
        "anchoredFirst": anchored_first(),
        "changed": {e: changed(e) for e in (1, 16, 256)},
        "changedJ": threshold(CHURN, p_clean(CHURN_BLOCKS)),
        "churn10000": changed(churn=10_000),
        "blocks64": changed(blocks=64),
        "fbSweep": {
            fb: [sampled(1, 8, fb), sampled(1, 256, fb), changed(1, fb)] for fb in (1e-5, 1e-4, 1e-3, 1e-2)
        },
        "posteriorChanged": posterior(
            [3, 3, 3, 23, 183, 1801, 17984], CHURN * p_clean(16), FILES * (1 - (1 - p_detect()))
        ),
        "pAttOneBlock8": p_att(1, 8),
        "cleanFile8": pc8,
    }


def main() -> None:
    out = tables()
    print(json.dumps(out, indent=2))
    rng = random.Random(SEED)
    print("Monte Carlo, seed", SEED)
    for e, m in ((1, 8), (16, 8), (64, 4)):
        est, half = mc_p_att(e, m, 200_000, rng)
        print(f"  P_att e={e} m={m}: exact {p_att(e, m):.5f}, sampled {est:.5f} +/- {half:.5f}")
    a = out["sampled"][8][0]
    pc = p_clean(8)
    exact = alarm(FILES - a, pc, a, p_att(1, 8), out["thresholds"][8][0])
    est, half = mc_alarm(FILES - a, pc, a, p_att(1, 8), out["thresholds"][8][0], 20_000, rng)
    print(f"  alarm at {a} files, m=8: exact {exact:.5f}, sampled {est:.5f} +/- {half:.5f}")


if __name__ == "__main__":
    main()
