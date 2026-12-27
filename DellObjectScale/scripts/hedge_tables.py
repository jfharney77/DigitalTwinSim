#!/usr/bin/env python3
"""Re-compute DCI-138's three tables without ``app/readtail.py``.

Written independently of the twin's module, so the two can be checked
against each other (``backend/tests/test_readtail.py`` does):

* Eager and width rows: the k-th order statistic of n i.i.d. reads has CDF
  ``I_p(k, n - k + 1)`` (the regularized incomplete beta at p = F(t)). This
  script evaluates that by a continued fraction, inverts it for p, then
  inverts the fragment CDF for t (closed form when nothing is slow, by
  Newton's method on the mixture otherwise). readtail.py sums the binomial
  terms and bisects on t.
* Delayed rows: a seeded Monte Carlo of the read (``random.Random``), where
  readtail.py has an exact formula. They agree to sampling error.

Units: one fragment's mean service time. Run: ``python3 hedge_tables.py``.
"""

from __future__ import annotations

import math
import random

K = 12          # data fragments: any 12 of 16 rebuild the chunk
SLOW = 0.02     # share of node reads that are slow
M = 10.0        # how much slower
Q = 0.99


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta (Lentz's method)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def p_for(k: int, n: int, q: float) -> float:
    """The per-read probability p at which P(at least k of n) = q."""
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if betainc(k, n - k + 1, mid) < q:
            lo = mid
        else:
            hi = mid
    return hi


def t_for(p: float, rho: float, s: float) -> float:
    """Invert F(t) = (1-s)(1-e^-th t) + s(1-e^-th t/M) for t."""
    th = 1.0 - rho
    if s == 0:
        return -math.log1p(-p) / th
    t = -math.log1p(-p) / th
    for _ in range(200):  # Newton; F is concave in t, so this converges
        f = (1 - s) * (1 - math.exp(-th * t)) + s * (1 - math.exp(-th * t / M)) - p
        df = (1 - s) * th * math.exp(-th * t) + s * th / M * math.exp(-th * t / M)
        step = f / df
        t -= step
        if abs(step) < 1e-13 * max(t, 1):
            break
    return t


def order_stat_quantile(k: int, n: int, rho: float, s: float, q: float = Q) -> float:
    return t_for(p_for(k, n, q), rho, s)


def eager(w: int, r: int, rho: float, s: float):
    """(p99, load) of a w-wide read with r extra parity reads; p99 None when
    unstable."""
    if r == 0:
        return order_stat_quantile(w, w, rho, s), rho
    load = rho * (K + r) / w
    if load >= 1:
        return None, load
    return order_stat_quantile(K, K + r, load, s), load


def _draw(rng: random.Random, th: float, s: float) -> float:
    rate = th / M if rng.random() < s else th
    return rng.expovariate(rate)


def delayed_mc(rho: float, s: float, r: int, n: int = 60_000, seed: int = 138):
    """Seeded simulation: 12 reads; at t_h (single-read p95) send r parity
    reads if any is still out; finish on the twelfth reply."""
    # The open share is load-free (all times scale with 1/theta): estimate it
    # with the same draws at theta = 1, then fix the load.
    t_h1 = t_for(0.95, 0.0, s)
    open_share = 1 - ((1 - s) * (1 - math.exp(-t_h1)) + s * (1 - math.exp(-t_h1 / M))) ** K
    load = rho * (1 + r * open_share / K)
    th = 1 - load
    t_h = t_h1 / th
    rng = random.Random(seed)
    done = []
    for _ in range(n):
        times = [_draw(rng, th, s) for _ in range(K)]
        if max(times) > t_h:
            times += [t_h + _draw(rng, th, s) for _ in range(r)]
        times.sort()
        done.append(times[K - 1])
    done.sort()
    return done[math.ceil(Q * n) - 1], load


def tables() -> dict:
    eager_rows = []
    for s in (0.0, SLOW):
        for rho in (0.3, 0.5, 0.7, 0.8, 0.85):
            p99 = [eager(K, r, rho, s)[0] for r in range(5)]
            eager_rows.append({"rho": rho, "s": s, "p99": p99})
    delayed_rows = [
        {"rho": rho, "s": s, "r": r, "p99": delayed_mc(rho, s, r)[0], "load": delayed_mc(rho, s, r, n=1)[1]}
        for rho, s, r in ((0.5, 0.0, 1), (0.5, SLOW, 2), (0.8, 0.0, 1), (0.8, SLOW, 2))
    ]
    width_rows = []
    for w in (1, 2, 4, 8, 12):
        hedged, load = eager(w, 1, 0.3, SLOW)
        width_rows.append({"w": w, "plain": eager(w, 0, 0.3, SLOW)[0], "load": load, "hedged": hedged})
    return {"eager": eager_rows, "delayed": delayed_rows, "width": width_rows}


def main() -> None:
    t = tables()
    fmt = lambda v: "unstable" if v is None else f"{v:.2f}"  # noqa: E731
    print("Eager hedge, p99 of a 12-wide read (T_s)")
    print("rho    s     r=0     r=1     r=2     r=3     r=4")
    for row in t["eager"]:
        print(f"{row['rho']:<5}  {row['s']:<4}  " + "  ".join(f"{fmt(v):>6}" for v in row["p99"]))
    print("\nDelayed hedge at the single-read p95 (seeded, 60,000 reads)")
    for row in t["delayed"]:
        print(f"rho {row['rho']}  s {row['s']}  r {row['r']}  p99 {row['p99']:.2f}  load {row['load']:.3f}")
    print("\nWidth, rho 0.3, s 0.02, m 10, eager r = 1")
    for row in t["width"]:
        print(f"w {row['w']:>2}  plain {row['plain']:.2f}  load {row['load']:.4f}  hedged {fmt(row['hedged'])}")


if __name__ == "__main__":
    main()
