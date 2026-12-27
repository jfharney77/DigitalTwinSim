#!/usr/bin/env python3
"""Independent re-computation of DCI-153's tables (DellCyberDetect).

Written apart from ``backend/app/restore.py`` on purpose: no import from the
app, exact Poisson probabilities with log x! as a running sum of logs
(not ``lgamma``), the fraction prior integrated with Simpson's rule instead of
the trapezoid, and the monotone version as an explicit double sum over the
grid instead of a running sum. ``backend/tests/test_restore.py`` runs this
and compares; run it by hand to print the tables:

    python3 DellCyberDetect/scripts/restore_tables.py
"""

from __future__ import annotations

import json
import math

N = 1_000_000
ALPHA = 1e-4
BETA = 0.99
AGES = [194, 164, 134, 104, 74, 44, 14]
K = 7
G = 601


def lam(f: float) -> float:
    return N * (ALPHA * (1 - f) + BETA * f)


LAM0 = lam(0.0)


_LOGFACT = [0.0]


def _logfact(x: int) -> float:
    """log x!, as a running sum of logs (no lgamma)."""
    while len(_LOGFACT) <= x:
        _LOGFACT.append(_LOGFACT[-1] + math.log(len(_LOGFACT)))
    return _LOGFACT[x]


def log_pmf(x: int, mean: float) -> float:
    """log Poisson pmf, exactly: x log(mean) - mean - log x!."""
    return x * math.log(mean) - mean - _logfact(x)


_LOG_PMF_CACHE: dict[tuple[int, float], float] = {}


def lp(x: int, mean: float) -> float:
    key = (x, mean)
    if key not in _LOG_PMF_CACHE:
        _LOG_PMF_CACHE[key] = log_pmf(x, mean)
    return _LOG_PMF_CACHE[key]


def tail(c: int, mean: float) -> float:
    return 1.0 - sum(math.exp(lp(x, mean)) for x in range(0, c))


def threshold() -> int:
    per = 1 - (1 - 1e-3) ** (1 / K)
    c = int(LAM0)
    while tail(c, LAM0) > per:
        c += 1
    return c


FS = [10 ** (-6 + 6 * i / (G - 1)) for i in range(G)]
# Simpson weights in log f (G odd), normalised: the log-uniform prior.
_SW = [1 if i in (0, G - 1) else (4 if i % 2 else 2) for i in range(G)]
WS = [w / sum(_SW) for w in _SW]
LAMS = [lam(f) for f in FS]


def lse(v: list[float]) -> float:
    m = max(v)
    return m + math.log(sum(math.exp(a - m) for a in v))


def log_m(x: int) -> float:
    return lse([math.log(w) + lp(x, L) for w, L in zip(WS, LAMS)])


def log_mono(xs: list[int]) -> float:
    """Explicit O(G^2) forward sum over ordered fractions, times n!."""
    cur = [math.log(w) + lp(xs[0], L) for w, L in zip(WS, LAMS)]
    for x in xs[1:]:
        nxt = []
        for i in range(G):
            nxt.append(math.log(WS[i]) + lp(x, LAMS[i]) + lse(cur[: i + 1]))
        cur = nxt
    return lse(cur) + math.log(math.factorial(len(xs)))


def prior(early: float = 0.02) -> list[float]:
    late = (1 - 0.01 - 3 * early) / 4
    return [early] * 3 + [late] * 4 + [0.01]


def posterior(counts: list[int], pri: list[float], mono: bool = False) -> list[float]:
    logs = []
    for j in range(1, K + 1):
        if pri[j - 1] == 0:
            logs.append(None)
            continue
        a = sum(lp(x, LAM0) for x in counts[: j - 1])
        b = log_mono(counts[j - 1:]) if mono else sum(log_m(x) for x in counts[j - 1:])
        logs.append(math.log(pri[j - 1]) + a + b)
    logs.append(math.log(pri[K]) + sum(lp(x, LAM0) for x in counts))
    z = lse([v for v in logs if v is not None])
    return [0.0 if v is None else math.exp(v - z) for v in logs]


def dirty(post: list[float]) -> list[float]:
    return [sum(post[: r + 1]) for r in range(K)]


def choose(pd: list[float], R: float) -> int:
    costs = [a + R * p for a, p in zip(AGES, pd)]
    return min(range(K), key=lambda i: (costs[i], -i)) + 1


def counts_for(first: int) -> list[int]:
    return [round(LAM0)] * 3 + [round(lam(first * 10 ** i / N)) for i in range(4)]


def tables(monotone: bool = True) -> dict:
    c = threshold()
    slow = counts_for(20)
    post = posterior(slow, prior())
    pd = dirty(post)
    out = {
        "threshold": c,
        "per_copy_false_alarm": tail(c, LAM0),
        "power_20": tail(c, lam(20 / N)),
        "bayes_factor": {x: math.exp(log_m(x) - lp(x, LAM0)) for x in (100, 110, 120, 130, 140, 150)},
        "slow_counts": slow,
        "posterior": post,
        "p_dirty": pd,
        "choice": {R: choose(pd, R) for R in (300, 1000, 10000)},
        "break_even_3_4": (AGES[2] - AGES[3]) / (pd[3] - pd[2]),
        "sweep": {n: dirty(posterior(counts_for(n), prior()))[3] for n in (10, 20, 50, 100)},
        "early": {e: dirty(posterior(slow, prior(e)))[2] for e in (0.0, 0.005, 0.02, 0.05)},
    }
    if monotone:
        mpd = dirty(posterior(slow, prior(), mono=True))
        out["monotone_p_dirty"] = mpd
        out["monotone_choice_1000"] = choose(mpd, 1000)
    return out


if __name__ == "__main__":
    print(json.dumps(tables(), indent=1, default=str))
