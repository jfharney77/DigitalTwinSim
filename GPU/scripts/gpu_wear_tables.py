#!/usr/bin/env python3
"""DCI-133: re-compute the wear tables independently of app/wearout.py.

Written from spec_33's formulas alone, with different numerics: steady die
temperatures by plain bisection on the two-node fixed point (wearout.py uses
Newton), and the planner as a dense scan (step 0.0001 in f) of g - lam D per
state with lam bisected on a linear scale, where wearout.py refines a
41-point grid and bisects log lam. Deterministic (no randomness to seed).

    python3 GPU/scripts/gpu_wear_tables.py

Compare with tests/test_wearout.py's pinned rows. Every constant here is a
copy of an estimate, H100-SXM's DCI-001 thermal block and spec_25 watts.
"""

from __future__ import annotations

import math

K = 8.617333262e-5
# H100-SXM: watts (spec_25), lanes, bytes per cycle, thermal (DCI-001)
IDLE, LANE_W, BYTE_W, LANES, BPC = 60.0, 0.13, 6.0, 4224, 16
R_TOTAL, LEAK, T_REF_LEAK, DOUBLING = 0.06, 0.5, 40.0, 25.0
FLOOR = 0.3
MECHS = (  # (weight, Ea eV, exponent of f, time exponent)
    (0.35, 0.85, 4.0, 1.0),  # EM: J^2 with J ~ f^2
    (0.25, 0.60, 40.0, 1.0),  # TDDB: V^40
    (0.40, 0.12, 3.5, 1 / 6),  # NBTI: (V^3.5 e^(-Ea/kT))^6
)
DESIGN = 5.0
KERNELS = {"compute": (40, 100), "memory": (100, 40)}  # (load, compute), pipelined, no prologue


def watts(kernel, f, t):
    load, comp = KERNELS[kernel]
    total = max(comp / f, load)
    u_c, u_m = (comp / f) / total, load / total
    leak = LEAK * IDLE * 2 ** ((t - T_REF_LEAK) / DOUBLING)
    return IDLE * (1 - LEAK) + leak + LANE_W * LANES * u_c * f**3 + BYTE_W * BPC * u_m


def steady(kernel, f, inlet):
    lo, hi = inlet, inlet + 150.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if inlet + R_TOTAL * watts(kernel, f, mid) - mid > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


T_R = steady("compute", 1.0, 35.0)


def rate(f, t):
    tk, rk = t + 273.15, T_R + 273.15
    s = 0.0
    for w, ea, fexp, m in MECHS:
        s += w * math.exp((fexp * math.log(f) + ea / K * (1 / rk - 1 / tk)) / m)
    return s / DESIGN


def life(kernel, f, inlet=35.0):
    return 1 / rate(f, steady(kernel, f, inlet))


def thr(kernel, f):
    load, comp = KERNELS[kernel]
    return max(comp, load) / max(comp / f, load)


MIX = [(0.6 * q, c, "compute") for c, q in ((25, .4), (35, .4), (45, .2))] + \
      [(0.4 * q, c, "memory") for c, q in ((25, .4), (35, .4), (45, .2))]
FS = [FLOOR + i * 0.0001 for i in range(int((1.1 - FLOOR) / 0.0001) + 1)]
TABLES = {(c, k): [(f, thr(k, f), rate(f, steady(k, f, c))) for f in FS] for _, c, k in MIX}


def best(c, k, lam):
    rows = TABLES[(c, k)]
    return max(rows, key=lambda r: r[1] - lam * r[2])


def policy(lam):
    picks = [best(c, k, lam) for _, c, k in MIX]
    return picks, sum(p * r[1] for (p, _, _), r in zip(MIX, picks)), sum(
        p * r[2] for (p, _, _), r in zip(MIX, picks))


def main():
    print(f"T_R = {T_R:.2f} C")
    for k, f in (("compute", .8), ("compute", .9), ("compute", 1.0), ("compute", 1.05),
                 ("compute", 1.1), ("memory", 1.0), ("memory", .4)):
        t = steady(k, f, 35.0)
        print(f"{k:8} f={f:<5} die {t:6.2f} C  {watts(k, f, t):5.0f} W  life {life(k, f):10.3f} y")
    for c in (25, 35, 45):
        print(f"coolant {c} C: {life('compute', 1.0, c):.2f} y")
    budget = 1 / 5.0
    lo, hi = FLOOR, 1.1
    for _ in range(80):
        mid = (lo + hi) / 2
        dmg = sum(p * rate(mid, steady(k, mid, c)) for p, c, k in MIX)
        lo, hi = (mid, hi) if dmg <= budget else (lo, mid)
    flat_thr = sum(p * thr(k, lo) for p, c, k in MIX)
    print(f"flat clock {lo:.4f}, throughput {flat_thr:.4f}")
    a, b = 0.0, 10.0
    for _ in range(60):
        mid = (a + b) / 2
        a, b = (a, mid) if policy(mid)[2] <= budget else (mid, b)
    picks, t, d = policy(b)
    print("equal marginal wear:", [round(r[0], 3) for r in picks], f"throughput {t:.4f}")
    a, b = 0.0, 10.0
    for _ in range(60):
        mid = (a + b) / 2
        a, b = (mid, b) if policy(mid)[1] >= flat_thr else (a, mid)
    print(f"at the flat throughput: life {1 / policy(a)[2]:.2f} y")


if __name__ == "__main__":
    main()
