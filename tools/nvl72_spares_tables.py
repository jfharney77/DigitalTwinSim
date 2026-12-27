#!/usr/bin/env python3
"""Recompute every table in NvidiaVeraRubinNVL72/spec_spares.md (DCI-263).

    NvidiaVeraRubinNVL72/backend/.venv/bin/python tools/nvl72_spares_tables.py          # print
    ... tools/nvl72_spares_tables.py --check    # the document agrees
    ... tools/nvl72_spares_tables.py --write    # rewrite its tables
    ... tools/nvl72_spares_tables.py --simulate # add the two event simulations

Independent of ``app/spares.py``. Only the constants' values are read from the
twin, so the tables follow them. Everything else is written again, another
way:

- the share of time j trays are down comes from a linear solve of the chain's
  balance equations (Gaussian elimination), not from the product formula;
- the same shares come a third time from a seeded event simulation of trays
  failing and crews repairing them;
- the checkpoint waste comes from the exact renewal formula for exponential
  interruptions, at the interval that minimises it by golden-section search,
  not from Young's first-order formula;
- the crossover repair times come from a scan and a secant step, not from
  bisection;
- a second simulation plays the job itself (work, checkpoint, interruption,
  restart, waiting for a tray) and measures goodput directly, which tests the
  step the closed form takes on trust: multiplying the share of time the job
  can run by one minus the waste.
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "NvidiaVeraRubinNVL72"
DOC = TWIN / "spec_spares.md"
sys.path[:0] = [str(TWIN / "backend"), str(ROOT)]

from app.spares import (  # noqa: E402  (constants only)
    CHECKPOINT_MIN, CREW_CHOICES, GPUS_PER_TRAY, LLAMA_GPUS,
    LLAMA_UNEXPECTED_INTERRUPTIONS, LLAMA_WINDOW_DAYS, REPAIR_HOURS,
    RESTART_MIN, THREE_TIMES, TRAYS,
)

N = TRAYS
LAM_H = LLAMA_UNEXPECTED_INTERRUPTIONS / (LLAMA_WINDOW_DAYS * 24.0) / (LLAMA_GPUS / GPUS_PER_TRAY)
C_H = CHECKPOINT_MIN / 60.0
R_H = RESTART_MIN / 60.0
MULTIPLIERS = {"baseline": 1.0, "three-times": THREE_TIMES}
USED = (N, N - 1, N - 2, N - 3)
BEGIN, END = "<!-- tables:begin -->", "<!-- tables:end -->"


# --- the chain, by linear solve ----------------------------------------------

def down_shares(lam: float, repair_h: float, crews: int, n: int = N) -> list[float]:
    """Solve pi Q = 0 with sum(pi) = 1 for trays down = 0..n."""
    size = n + 1
    # Column j of Q holds the flows into state j. Build Q transposed, row j =
    # balance equation of state j, then replace the last with the sum.
    a = [[0.0] * (size + 1) for _ in range(size)]
    for j in range(size):
        up = (n - j) * lam
        down = min(j, crews) / repair_h
        a[j][j] -= up + down
        if j + 1 < size:
            a[j + 1][j] += up
        if j > 0:
            a[j - 1][j] += down
    a[-1] = [1.0] * size + [1.0]
    for col in range(size):
        pivot = max(range(col, size), key=lambda r: abs(a[r][col]))
        a[col], a[pivot] = a[pivot], a[col]
        for r in range(size):
            if r != col and a[r][col]:
                f = a[r][col] / a[col][col]
                a[r] = [x - f * y for x, y in zip(a[r], a[col])]
    return [a[j][size] / a[j][j] for j in range(size)]


def can_run(shares: list[float], m: int) -> float:
    return math.fsum(shares[j] for j in range(N - m + 1))


# --- checkpoint waste, exactly -------------------------------------------------

def efficiency(tau: float, rate: float) -> float:
    """Useful share of running time when interruptions are exponential.

    A segment is ``tau`` of work and a checkpoint. After an interruption the
    job restarts for ``R_H`` and begins the segment again; the restart can be
    interrupted too. The expected time to finish one segment is then
    ``(1/rate + R) (exp(rate (tau + C)) - 1)``, and ``tau`` of it is kept."""
    return tau / ((1.0 / rate + R_H) * math.expm1(rate * (tau + C_H)))


def best_interval(rate: float) -> float:
    lo, hi = 1e-3, 500.0
    g = (math.sqrt(5.0) - 1.0) / 2.0
    x1, x2 = hi - g * (hi - lo), lo + g * (hi - lo)
    for _ in range(200):
        if efficiency(x1, rate) < efficiency(x2, rate):
            lo, x1 = x1, x2
            x2 = lo + g * (hi - lo)
        else:
            hi, x2 = x2, x1
            x1 = hi - g * (hi - lo)
    return 0.5 * (lo + hi)


def young(rate: float) -> tuple[float, float]:
    """Young's interval and first-order waste, written out again."""
    tau = (2.0 * C_H / rate) ** 0.5
    return tau, C_H / tau + rate * tau / 2.0 + rate * R_H


def goodput(lam: float, repair_h: float, crews: int, m: int, exact: bool = False) -> float:
    shares = down_shares(lam, repair_h, crews)
    rate = m * lam
    kept = efficiency(best_interval(rate), rate) if exact else 1.0 - young(rate)[1]
    return m / N * can_run(shares, m) * kept


# --- crossovers, by scan and secant ------------------------------------------

def crossover(lam: float, crews: int, m: int, exact: bool = False) -> float | None:
    def gap(h: float) -> float:
        return goodput(lam, h, crews, m, exact) - goodput(lam, h, crews, m - 1, exact)

    prev_h, prev = 1.0, gap(1.0)
    if prev <= 0:
        return None
    h = 1.0
    while h < 2000.0:
        h = min(2000.0, h * 1.05)
        now = gap(h)
        if now <= 0:
            a, fa, b, fb = prev_h, prev, h, now
            for _ in range(60):
                c = b - fb * (b - a) / (fb - fa)
                fc = gap(c)
                if abs(fc) < 1e-15:
                    return c
                if fc > 0:
                    a, fa = c, fc
                else:
                    b, fb = c, fc
            return c
        prev_h, prev = h, now
    return None


# --- event simulations ---------------------------------------------------------

def simulate_chain(lam: float, repair_h: float, crews: int, years: float, seed: int) -> list[float]:
    """Time-share of each number of trays down, from simulated events."""
    rng = random.Random(seed)
    horizon = years * 8760.0
    t, down = 0.0, 0
    spent = [0.0] * (N + 1)
    while t < horizon:
        fail = (N - down) * lam
        fix = min(down, crews) / repair_h
        dt = rng.expovariate(fail + fix)
        spent[down] += dt
        t += dt
        down += 1 if rng.random() * (fail + fix) < fail else -1
    return [s / t for s in spent]


def simulate_job(lam: float, repair_h: float, crews: int, m: int, years: float, seed: int) -> float:
    """Goodput of a job on ``m`` trays, measured by playing it.

    The job works ``tau`` (Young's interval), writes a checkpoint for ``C``,
    and keeps the ``tau``. A failure of one of its trays throws away the
    unfinished segment; the job restarts for ``R`` when ``m`` trays are up,
    and waits when they are not. A failure of an idle tray does not touch it.
    """
    rng = random.Random(seed)
    horizon = years * 8760.0
    tau = young(m * lam)[0]
    segment = tau + C_H
    t, down, kept = 0.0, 0, 0.0
    waiting, restart_left, progress = False, 0.0, 0.0
    while t < horizon:
        fail = (N - down) * lam
        fix = min(down, crews) / repair_h
        dt = rng.expovariate(fail + fix)
        t += dt
        if not waiting:
            used = min(dt, restart_left)
            restart_left -= used
            run = dt - used
            if run > 0:
                done, progress = divmod(progress + run, segment)
                kept += done * tau
        if rng.random() * (fail + fix) < fail:
            up_before = N - down
            down += 1
            if not waiting and rng.random() * up_before < m:
                progress, restart_left = 0.0, R_H
            if N - down < m:
                waiting = True
        else:
            down -= 1
            if waiting and N - down >= m:
                waiting, progress, restart_left = False, 0.0, R_H
    return m / N * kept / t


# --- the document's tables -------------------------------------------------------

def tables() -> str:
    out = []
    out += ["Share of time a job on m trays can run, A(m), one crew:", "",
            "| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |", "|---|---|---|---|---|---|"]
    for name, k in MULTIPLIERS.items():
        for hours in REPAIR_HOURS:
            sh = down_shares(LAM_H * k, hours, 1)
            out.append(f"| {name} | {hours:g} | " + " | ".join(f"{can_run(sh, m):.4f}" for m in USED) + " |")
    for crews in CREW_CHOICES:
        out += ["", f"Goodput G(m), percent of the rack, {crews} crew{'s' if crews > 1 else ''} "
                "(best in bold):", "",
                "| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |", "|---|---|---|---|---|---|"]
        for name, k in MULTIPLIERS.items():
            for hours in REPAIR_HOURS:
                g = [100 * goodput(LAM_H * k, hours, crews, m) for m in USED]
                cells = [f"**{v:.2f}**" if v == max(g) else f"{v:.2f}" for v in g]
                out.append(f"| {name} | {hours:g} | " + " | ".join(cells) + " |")
    out += ["", "Crossover repair times, hours (Young's waste, then the exact renewal waste):", "",
            "| Rate | Crews | 18 to 17 | 17 to 16 | 18 to 17, exact | 17 to 16, exact |",
            "|---|---|---|---|---|---|"]
    for name, k in MULTIPLIERS.items():
        for crews in CREW_CHOICES:
            v = [crossover(LAM_H * k, crews, m, exact) for exact in (False, True) for m in (N, N - 1)]
            out.append(f"| {name} | {crews} | " + " | ".join("none" if x is None else f"{x:.1f}" for x in v) + " |")
    out += ["", "Checkpoint interval and waste (Young, then exact):", "",
            "| Rate | m | Young interval (h) | Young waste | best interval (h) | exact waste | difference (points) |",
            "|---|---|---|---|---|---|---|"]
    for name, k in MULTIPLIERS.items():
        for m in USED:
            rate = m * LAM_H * k
            tau, w = young(rate)
            best = best_interval(rate)
            exact = 1.0 - efficiency(best, rate)
            out.append(f"| {name} | {m} | {tau:.2f} | {100 * w:.2f}% | {best:.2f} | "
                       f"{100 * exact:.2f}% | {100 * (w - exact):+.3f} |")
    sh = down_shares(LAM_H, 72.0, 1)
    out += ["", "Trays down at the baseline rate and 72 h, one crew: "
            + ", ".join(f"{j} down {sh[j]:.4f}" for j in range(4)) + "."]
    return "\n".join(out)


def simulation_report(years: float) -> str:
    out = ["| Case | m | closed form | simulated | difference |", "|---|---|---|---|---|"]
    for name, k, hours in (("baseline, 72 h", 1.0, 72.0), ("three-times, 168 h", THREE_TIMES, 168.0)):
        sim = simulate_chain(LAM_H * k, hours, 1, years, seed=263)
        sh = down_shares(LAM_H * k, hours, 1)
        for m in (N, N - 1):
            a, b = can_run(sh, m), can_run(sim, m)
            out.append(f"| A(m), {name} | {m} | {a:.4f} | {b:.4f} | {b - a:+.4f} |")
        for m in (N, N - 1, N - 2):
            a = goodput(LAM_H * k, hours, 1, m)
            b = simulate_job(LAM_H * k, hours, 1, m, years, seed=263 + m)
            out.append(f"| G(m), {name} | {m} | {100 * a:.2f}% | {100 * b:.2f}% | {100 * (b - a):+.2f} points |")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--years", type=float, default=1e5)
    args = ap.parse_args()
    block = tables()
    if args.check or args.write:
        text = DOC.read_text()
        head, rest = text.split(BEGIN, 1)
        old, tail = rest.split(END, 1)
        if args.write:
            DOC.write_text(f"{head}{BEGIN}\n{block}\n{END}{tail}")
            print(f"wrote {DOC.relative_to(ROOT)}")
            return 0
        if old.strip() != block.strip():
            print(f"{DOC.relative_to(ROOT)}: tables are stale; run with --write")
            return 1
        print(f"{DOC.relative_to(ROOT)}: tables agree")
        return 0
    print(block)
    if args.simulate:
        print()
        print(simulation_report(args.years))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
