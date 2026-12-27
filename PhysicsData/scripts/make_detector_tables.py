#!/usr/bin/env python3
"""Pin the CUSUM and EWMA calibration tables (DCI-099).

For each detector parameter on a grid (CUSUM's ``h``, EWMA's ``L``) this
computes the in-control average run length ARL0 (mean hours to a false alarm
on unit white noise, starting from a reset) by solving the run-length
integral equation with a Nystrom method on composite Gauss-Legendre panels,
and writes the table to ``backend/app/detector_tables.py``. It then checks a
few rows by simulation with the engine's own noise generator
(``app.detect.gauss``), 10,000 in-control runs per checked row, fixed seed.

    python3 PhysicsData/scripts/make_detector_tables.py           # rewrite + check
    python3 PhysicsData/scripts/make_detector_tables.py --check   # table matches a fresh solve

CUSUM is two-sided; its ARL0 combines the two one-sided ARLs as
1/ARL = 1/ARL+ + 1/ARL- (Lucas and Crosier), which is ARL+/2 here by symmetry.
The simulation rows say how good that combination is at kappa = 0.25.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent / "backend"
sys.path.insert(0, str(BACKEND))

OUT = BACKEND / "app" / "detector_tables.py"
KAPPA = 0.25
LAM = 0.05
NODES = 8
SIM_RUNS = 10_000
SIM_SEED = 20261210

CUSUM_GRID = [round(0.25 * i, 2) for i in range(1, 49)] + [float(h) for h in range(13, 41)]
EWMA_GRID = [round(0.25 * i, 2) for i in range(2, 29)]


def gauss_legendre(n: int) -> list[tuple[float, float]]:
    out = []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1)
            dx = p1 / dp
            x -= dx
            if abs(dx) < 1e-15:
                break
        out.append((x, 2.0 / ((1 - x * x) * dp * dp)))
    return out


GL = gauss_legendre(NODES)


def panels(lo: float, hi: float, width: float) -> list[tuple[float, float]]:
    n = max(1, math.ceil((hi - lo) / width))
    step = (hi - lo) / n
    pts = []
    for j in range(n):
        a = lo + j * step
        for x, w in GL:
            pts.append((a + (x + 1) * step / 2, w * step / 2))
    return pts


def pdf(x: float) -> float:
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2))


def solve(a: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        a[c], a[p] = a[p], a[c]
        b[c], b[p] = b[p], b[c]
        piv = a[c][c]
        rowc = a[c]
        for r in range(c + 1, n):
            f = a[r][c] / piv
            if f:
                rowr = a[r]
                for k in range(c, n):
                    rowr[k] -= f * rowc[k]
                b[r] -= f * b[c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (b[r] - sum(a[r][k] * x[k] for k in range(r + 1, n))) / a[r][r]
    return x


def cusum_arl0(h: float) -> float:
    """Two-sided CUSUM ARL0 from S = 0. One side: L(u) = 1 + L(0) Phi(kappa - u)
    + int_0^h L(y) phi(y - u + kappa) dy, unknowns L(0) and L at the nodes."""
    pts = panels(0.0, h, 1.0)
    us = [0.0] + [y for y, _ in pts]
    n = len(us)
    a = [[0.0] * n for _ in range(n)]
    for i, u in enumerate(us):
        a[i][i] += 1.0
        a[i][0] -= cdf(KAPPA - u)
        for j, (y, w) in enumerate(pts, start=1):
            a[i][j] -= w * pdf(y - u + KAPPA)
    one_sided = solve(a, [1.0] * n)[0]
    return one_sided / 2.0


def ewma_arl0(L: float) -> float:
    """EWMA ARL0 from z = 0: ARL(z) = 1 + int_{-c}^{c} ARL(y) phi((y - (1-lam) z)/lam)/lam dy."""
    c = L * math.sqrt(LAM / (2 - LAM))
    pts = panels(-c, c, LAM)
    us = [0.0] + [y for y, _ in pts]
    n = len(us)
    a = [[0.0] * n for _ in range(n)]
    for i, z in enumerate(us):
        a[i][i] += 1.0
        for j, (y, w) in enumerate(pts, start=1):
            a[i][j] -= w * pdf((y - (1 - LAM) * z) / LAM) / LAM
    return solve(a, [1.0] * n)[0]


def simulate_arl0(detector: str, limit: float, runs: int, seed: int) -> float:
    from app.detect import gauss, initial_state, step

    total = 0
    t = 0
    for run in range(runs):
        state = initial_state(detector)
        while True:
            state, _, fired = step(detector, state, gauss(t, run % 997, seed), limit)
            t += 1
            total += 1
            if fired:
                break
    return total / runs


def build() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    cus = [(h, cusum_arl0(h)) for h in CUSUM_GRID]
    ew = [(L, ewma_arl0(L)) for L in EWMA_GRID]
    return cus, ew


def render(cus, ew, checks) -> str:
    def rows(t):
        return "\n".join(f"    ({p!r}, {a:.6g})," for p, a in t)

    check_lines = "\n".join(f"#   {c}" for c in checks)
    return f'''"""Detector calibration tables (DCI-099). GENERATED by
PhysicsData/scripts/make_detector_tables.py -- do not edit by hand.

(parameter, in-control ARL0 in hours) on unit white noise, starting from a
reset. CUSUM: h with kappa = {KAPPA}, two-sided (Lucas-Crosier combination of
the one-sided ARLs). EWMA: L with lambda = {LAM}. Solved with a Nystrom
method ({NODES}-point Gauss-Legendre panels), not simulated. Simulation
checks with the engine's own generator, {SIM_RUNS:,} runs each, seed {SIM_SEED}:
{check_lines}
"""

CUSUM_TABLE: tuple[tuple[float, float], ...] = (
{rows(cus)}
)

EWMA_TABLE: tuple[tuple[float, float], ...] = (
{rows(ew)}
)
'''


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    cus, ew = build()
    if args.check:
        from app.detector_tables import CUSUM_TABLE, EWMA_TABLE

        bad = [(p, a, b) for (p, a), (_, b) in zip(cus + ew, CUSUM_TABLE + EWMA_TABLE)
               if abs(a - b) / b > 1e-5]
        if bad or len(cus) + len(ew) != len(CUSUM_TABLE) + len(EWMA_TABLE):
            print("detector tables are stale:", bad[:5])
            return 1
        print("detector tables match a fresh solve")
        return 0
    # Write the solved table first so the simulation can calibrate from it.
    OUT.write_text(render(cus, ew, ["(pending)"]))
    import importlib

    import app.detect as detect
    import app.detector_tables as tables
    importlib.reload(tables)
    importlib.reload(detect)
    checks = []
    for k in (2.0, 3.0):
        target = detect.arl0_for_k(k)
        for det in ("cusum", "ewma"):
            lim = detect.limit_for(det, k)
            sim = simulate_arl0(det, lim, SIM_RUNS, SIM_SEED)
            checks.append(f"k = {k}: {det} limit {lim:.3f}, table ARL0 {target:.1f} h, "
                          f"simulated {sim:.1f} h ({100 * (sim / target - 1):+.1f} %)")
            print(checks[-1], flush=True)
    OUT.write_text(render(cus, ew, checks))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
