#!/usr/bin/env python3
"""Recompute the PowerMax SPS tables without the engine (DCI-193).

``DellPowerMax/backend/app/sps.py`` steps the discharge through time. This
script integrates the closed-form current over state of charge with
Gauss-Legendre quadrature, finds the crossing times by secant iteration and the
pair probability by conditioning on one battery's error. It shares no code with
the engine; ``DellPowerMax/backend/tests/test_sps.py`` holds the two together.

    python3 tools/powermax_sps_tables.py          # the tables in spec_sps.md

All battery, vault and policy constants are illustrative estimates.
"""

from __future__ import annotations

import math

N, V_CELL, DV_CELL, Q0, R0 = 14, 3.0, 1.1, 1.25, 0.30
V_MIN, DV = N * V_CELL, N * DV_CELL
EA, RG, T_REF, YEARS_REF, FADE, RISE = 50_000.0, 8.314, 298.15, 5.0, 0.20, 0.60
POWER, ETA, VAULT, T_FIX, MARGIN = 450.0, 0.92, 4.0, 5.0, 1.25
P_B = POWER / ETA
SIGMA = 0.06


def _legendre(n: int) -> list[tuple[float, float]]:
    """Nodes and weights on [-1, 1], by Newton's method."""
    out = []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1)
            step = p1 / dp
            x -= step
            if abs(step) < 1e-15:
                break
        out.append((x, 2 / ((1 - x * x) * dp * dp)))
    return out


GL = _legendre(24)


def integrate(f, lo: float, hi: float) -> float:
    mid, half = (hi + lo) / 2, (hi - lo) / 2
    return half * sum(w * f(mid + half * x) for x, w in GL)


def pack(years: float, temp_c: float) -> tuple[float, float]:
    accel = math.exp(-EA / RG * (1 / (temp_c + 273.15) - 1 / T_REF))
    k = accel * math.sqrt(years / YEARS_REF)
    return Q0 * max(0.0, 1 - FADE * k), R0 * (1 + RISE * k)


def tau(years: float, temp_c: float, knee_v: float = 0.0, knee_s: float = 0.3,
        p_b: float = P_B) -> tuple[float, float]:
    """(runtime in s, state of charge stranded). ``knee_v`` bends the
    open-circuit line down by that many volts at empty, fading to none at
    ``knee_s``: the sensitivity the linear curve leaves out."""
    q, r = pack(years, temp_c)

    def voc(s: float) -> float:
        bend = max(0.0, 1 - s / knee_s)
        return V_MIN + DV * s - knee_v * bend * bend

    def current(s: float) -> float:
        v = voc(s)
        return (v - math.sqrt(v * v - 4 * p_b * r)) / (2 * r)

    # Terminal voltage is V_MIN where the open-circuit voltage is V_MIN + P R / V_MIN.
    need = V_MIN + p_b * r / V_MIN
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if voc(mid) < need else (lo, mid)
    s_star = hi
    cut = [s_star] + ([knee_s] if knee_v and s_star < knee_s else []) + [1.0]
    total = sum(integrate(lambda s: 1 / current(s), a, b) for a, b in zip(cut, cut[1:]))
    return 3600 * q * total, s_star


def first_order_tau(years: float, temp_c: float) -> float:
    q, r = pack(years, temp_c)
    s = P_B * r / (V_MIN * DV)
    return 3600 * q / P_B * (V_MIN * (1 - s) + DV * (1 - s * s) / 2)


def naive_tau(years: float, temp_c: float) -> float:
    q, _ = pack(years, temp_c)
    return q * (V_MIN + DV / 2) * ETA * 3600 / POWER


def limit_gb(seconds: float) -> float:
    return max(0.0, VAULT * (seconds / MARGIN - T_FIX))


def crossing(limit: float, temp_c: float) -> float:
    """Age at which the model's limit falls to ``limit``: secant on sqrt(age),
    in which the aging law is close to linear."""
    f = lambda u: limit_gb(tau(u * u, temp_c)[0]) - limit
    a, b = 1.0, 2.0
    for _ in range(60):
        fa, fb = f(a), f(b)
        if abs(fb) < 1e-7 or fa == fb:
            break
        a, b = b, max(0.0, b - fb * (b - a) / (fb - fa))
    return b * b


def phi(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2))


def pair_loss(rho: float, z: float = (1 - 1 / MARGIN) / SIGMA) -> float:
    """Integral of the first error's density times the second's conditional CDF."""
    if rho == 0:
        return phi(-z) ** 2
    c = math.sqrt(1 - rho * rho)
    f = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi) * phi((-z - rho * x) / c)
    edges = [-z - 12 + k for k in range(13)]
    return sum(integrate(f, a, b) for a, b in zip(edges, edges[1:]))


def main() -> None:
    print("Table 1: age | 25 C: tau s, stranded, limit GB | 35 C: tau s, stranded, limit GB")
    for y in (0, 1, 2, 3, 5, 7):
        cells = []
        for t in (25, 35):
            s, soc = tau(y, t)
            cells.append(f"{s:6.1f} {soc:.3f} {limit_gb(s):7.1f}")
        print(f"  {y} y | " + " | ".join(cells))
    print("\nTable 2: case | naive tau, model tau | naive GB, model GB")
    for y, t in ((0, 25), (5, 25), (3, 35), (5, 35)):
        n, m = naive_tau(y, t), tau(y, t)[0]
        print(f"  {y} y, {t} C | {n:6.1f} {m:6.1f} | {limit_gb(n):7.1f} {limit_gb(m):7.1f}")
    print("\nTable 3: cabinet C | years until a fixed 512 GB limit is unsafe")
    for t in (20, 25, 30, 35, 40):
        print(f"  {t} | {crossing(512, t):5.2f}")
    print("\nTable 4: rho | P(both flushes fail)")
    for rho in (0, 0.5, 0.9):
        print(f"  {rho} | {pair_loss(rho):.2e}")
    print(f"\nsingle flush fails: {phi(-(1 - 1 / MARGIN) / SIGMA):.2e} (error against the reading),"
          f" {phi(-(MARGIN - 1) / SIGMA):.2e} (error against the true runtime)")
    print(f"first-order runtime, new: {first_order_tau(0, 25):.1f} s against {tau(0, 25)[0]:.1f} s")
    print(f"dump-all 1,024 GB needs {MARGIN * (1024 / VAULT + T_FIX):.0f} s")
    print("\nsensitivity to a 1.4 V knee below 30% charge (tau s / limit GB):")
    for y, t in ((0, 25), (5, 25), (5, 35), (7, 35)):
        a, b = tau(y, t)[0], tau(y, t, knee_v=1.4)[0]
        print(f"  {y} y, {t} C | linear {a:6.1f} {limit_gb(a):7.1f} | knee {b:6.1f} {limit_gb(b):7.1f}")


if __name__ == "__main__":
    main()
