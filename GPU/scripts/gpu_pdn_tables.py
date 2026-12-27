#!/usr/bin/env python3
"""DCI-118: re-compute the H100 droop table independently of app/pdn.py.

app/pdn.py integrates the ladder exactly (a matrix exponential) and builds
ramps by superposing the step response. This script does neither: it writes
the six circuit equations out by hand and integrates each case directly with
classical fourth-order Runge-Kutta on a fine grid, ramp input included, then
bisects the shortest safe ramp with whole runs. Plain Python, no imports from
the app. Slow on purpose (about a minute); run it after changing the ladder:

    python3 GPU/scripts/gpu_pdn_tables.py

and compare with tests/test_pdn.py's pinned rows.
"""

from __future__ import annotations

import math

# The H100-class ladder, regulator first (DCI-118, all illustrative).
L = (20e-12, 3e-12, 1e-12)
R = (20e-6, 10e-6, 10e-6)
C = (20e-3, 1e-3, 2.5e-6)
ESR = (19e-6, 33e-6, 0.2e-3)
VDD, EPS = 0.80, 0.05
WATTS = 0.13 * 4224  # lane_w x lanes on H100-SXM
DI = WATTS / VDD

# (step, end): fine while the die stage rings, then coarser.
SCHEDULE = ((0.01e-9, 400e-9), (0.1e-9, 10e-6), (0.5e-9, 60e-6))


def rhs(y, u):
    i3, c3, i2, c2, i1, c1 = y
    v3 = c3 + ESR[0] * (i3 - i2)
    v2 = c2 + ESR[1] * (i2 - i1)
    v1 = c1 + ESR[2] * (i1 - u)
    return (
        (-R[0] * i3 - v3) / L[0], (i3 - i2) / C[0],
        (v3 - R[1] * i2 - v2) / L[1], (i2 - i1) / C[1],
        (v2 - R[2] * i1 - v1) / L[2], (i1 - u) / C[2],
    ), v1


def run(ramp_s: float) -> float:
    """Worst die sag in volts for a current rising 0 -> DI over ramp_s."""

    def u(t):
        if ramp_s <= 0:
            return DI if t > 0 else 0.0
        return DI * min(1.0, max(0.0, t / ramp_s))

    y = (0.0,) * 6
    t = 0.0
    worst = 0.0
    for h, end in SCHEDULE:
        while t < end - 1e-18:
            k1, _ = rhs(y, u(t + 1e-18))
            k2, _ = rhs(tuple(a + h / 2 * b for a, b in zip(y, k1)), u(t + h / 2))
            k3, _ = rhs(tuple(a + h / 2 * b for a, b in zip(y, k2)), u(t + h / 2))
            k4, _ = rhs(tuple(a + h * b for a, b in zip(y, k3)), u(t + h))
            y = tuple(a + h / 6 * (p + 2 * q + 2 * r + s)
                      for a, p, q, r, s in zip(y, k1, k2, k3, k4))
            t += h
            _, v = rhs(y, u(t))
            worst = max(worst, -v)
    return worst


def main() -> None:
    rt = sum(R)
    load = rt * DI
    budget = EPS * VDD - load
    print(f"dI = {DI:.1f} A, load line {load * 1e3:.2f} mV, budget {budget * 1e3:.2f} mV")
    print("ramp       peak sag   beyond load line")
    for ns in (0, 10, 30, 100, 300, 1000, 3000, 10000):
        peak = run(ns * 1e-9)
        print(f"{ns:>6} ns  {peak * 1e3:7.1f} mV  {(peak - load) * 1e3:7.1f} mV")
    lo, hi = 100e-9, 300e-9
    while hi - lo > 0.5e-9:
        mid = (lo + hi) / 2
        if run(mid) - load <= budget:
            hi = mid
        else:
            lo = mid
    print(f"shortest ramp inside the budget: {hi * 1e9:.1f} ns")


if __name__ == "__main__":
    main()
