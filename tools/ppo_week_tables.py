#!/usr/bin/env python3
"""Recompute DellPowerProtectOne's weekly-full tables without the backend (DCI-373).

    python3 tools/ppo_week_tables.py           # the tables, as text
    python3 tools/ppo_week_tables.py --json    # the same, as JSON

This file imports nothing from ``DellPowerProtectOne/backend`` and shares no code
with ``app/week.py``. It does four things the backend does not:

1. **Regenerates the estate** from ``random.Random(371)``. The backend holds the
   240 sizes as a frozen table, because a pure module cannot import ``random``.
2. **Re-evaluates a night** with its own longest-job-first (a plain list and a
   linear search for the least loaded stream; the backend uses a heap), and
   brackets the night's true optimum between a third lower bound and MULTIFIT
   (first-fit-decreasing under a bisected deadline).
3. **Finds the week's optimum a different way.** The backend places fulls
   greedily by resulting makespan and then swaps. This file asks the dual
   question: given a deadline ``T``, can every full be placed so that each
   night packs into ``S`` bins of size ``T``? If the answer is yes at the
   week's floor, the floor is the optimum, by the bound and by the packing in
   hand.
4. **Solves small estates exactly**: every assignment of fulls to nights, and
   every night scheduled by branch and bound. That is the reference the
   backend's heuristic is measured against, since the floor argument only
   proves optimality when a schedule reaches the floor.

It also runs the seeded Monte Carlo over change rates that the spec asks for.
The backend serves no probability because it cannot draw random numbers.

Work is in whole megabytes throughout, so every figure is an exact integer
until it is divided by the stream rate for printing.
"""

from __future__ import annotations

import json
import math
import random
import sys
from itertools import product

SEED = 371
S = 16                 # streams (estimate)
RATE_GB_H = 468.0      # one stream, 130 MB/s (estimate)
SLICE_MB = 200_000     # Dell's default Dynamic NAS slice, 200 GB
N_NIGHTS = 7

# kind: (count, mean GB, coefficient of variation, daily change %, sliced?)
SHAPE = {
    "vm": (180, 100.0, 0.8, 3, False),
    "db": (40, 500.0, 0.6, 5, False),
    "nas": (20, 1500.0, 0.7, 1, True),
}

# mode: (kinds that take a weekly full, slice NAS?)
MODES = {
    "every-asset": (("vm", "db", "nas"), False),
    "nas-sliced": (("vm", "db", "nas"), True),
    "databases-only": (("db",), False),
}


# --- the estate --------------------------------------------------------------------


def estate(seed: int = SEED) -> list[tuple[str, str, int, int, bool]]:
    """(id, kind, size MB, change %, sliced?) drawn kind by kind from one stream."""
    rng = random.Random(seed)
    rows = []
    for kind, (count, mean, cv, change, sliced) in SHAPE.items():
        sigma2 = math.log(1.0 + cv * cv)
        mu = math.log(mean) - sigma2 / 2.0
        for i in range(count):
            gb = rng.lognormvariate(mu, math.sqrt(sigma2))
            rows.append((f"{kind}-{i + 1:03d}", kind, round(gb * 1000), change, sliced))
    return rows


def nightly_change(size: int, pct: int) -> int:
    return int((size * pct + 50) // 100)


def pieces(size: int, sliced: bool, slice_mb: int) -> list[int]:
    if not (sliced and slice_mb and size > slice_mb):
        return [size]
    count = (size + slice_mb - 1) // slice_mb
    small = size // count
    big = size - small * count          # this many pieces carry one MB more
    return [small + 1] * big + [small] * (count - big)


def night_sizes(rows, kinds, slice_mb, nights_of, night) -> list[int]:
    """Every job of one night: fulls placed on it, an incremental of the rest."""
    out: list[int] = []
    for (_, kind, size, pct, sliced), where in zip(rows, nights_of):
        if kind in kinds and where == night:
            out += pieces(size, sliced, slice_mb)
        else:
            out.append(nightly_change(size, pct))
    return out


# --- one night ---------------------------------------------------------------------


def longest_first(jobs: list[int], streams: int) -> int:
    """LPT by hand: each job to the first least-loaded stream."""
    load = [0] * streams
    for job in sorted(jobs)[::-1]:
        k = 0
        for s in range(1, streams):
            if load[s] < load[k]:
                k = s
        load[k] += job
    return max(load)


def lower_bound(jobs: list[int], streams: int) -> int:
    """max of: work over streams (rounded up), the longest job, and for each k
    the k+1 smallest of the k*streams+1 longest jobs (one stream must take
    k+1 of them)."""
    if not jobs:
        return 0
    desc = sorted(jobs, reverse=True)
    best = max(-(-sum(desc) // streams), desc[0])
    k = 1
    while k * streams + 1 <= len(desc):
        top = desc[: k * streams + 1]
        best = max(best, sum(top[-(k + 1):]))
        k += 1
    return best


def fits_ffd(desc: list[int], streams: int, deadline: int) -> bool:
    """First-fit-decreasing into ``streams`` bins of size ``deadline``."""
    room = [deadline] * streams
    for job in desc:
        for s in range(streams):
            if room[s] >= job:
                room[s] -= job
                break
        else:
            return False
    return True


def multifit(jobs: list[int], streams: int, lo: int, hi: int) -> int:
    """Smallest deadline in [lo, hi] at which FFD packs the jobs (bisection;
    ``hi`` is returned if FFD never does better)."""
    desc = sorted(jobs, reverse=True)
    if not fits_ffd(desc, streams, hi):
        return hi
    while lo < hi:
        mid = (lo + hi) // 2
        if fits_ffd(desc, streams, mid):
            hi = mid
        else:
            lo = mid + 1
    return hi


def bracket(jobs: list[int], streams: int) -> tuple[int, int, int]:
    """(lower bound, best schedule found, LPT). The optimum lies between the
    first two; equal means proved."""
    lpt = longest_first(jobs, streams)
    lb = lower_bound(jobs, streams)
    return lb, min(lpt, multifit(jobs, streams, lb, lpt)), lpt


def exact_makespan(jobs: list[int], streams: int) -> int:
    """Branch and bound over job-to-stream choices. Small inputs only."""
    desc = sorted(jobs, reverse=True)
    best = longest_first(desc, streams)
    floor = lower_bound(desc, streams)
    load = [0] * streams

    def place(i: int, used: int) -> None:
        nonlocal best
        if best == floor:
            return
        if i == len(desc):
            best = min(best, max(load))
            return
        seen = set()
        for s in range(min(used + 1, streams)):   # an empty stream is any empty stream
            if load[s] in seen or load[s] + desc[i] >= best:
                continue
            seen.add(load[s])
            load[s] += desc[i]
            place(i + 1, max(used, s + 1))
            load[s] -= desc[i]

    place(0, 0)
    return best


# --- the week ----------------------------------------------------------------------


def week_floor(rows, kinds, slice_mb, streams=S, nights=N_NIGHTS) -> tuple[int, int, int]:
    """(floor, work part, longest-job part), built from the week's job list."""
    week_jobs: list[int] = []      # every job that runs at some point in the week
    for _, kind, size, pct, sliced in rows:
        change = nightly_change(size, pct)
        if kind in kinds:
            week_jobs += pieces(size, sliced, slice_mb) + [change] * (nights - 1)
        else:
            week_jobs += [change] * nights
    work = -(-sum(week_jobs) // (nights * streams))
    longest = max(week_jobs)
    return max(work, longest), work, longest


def evaluate(rows, kinds, slice_mb, nights_of, streams=S, nights=N_NIGHTS) -> list[int]:
    return [
        longest_first(night_sizes(rows, kinds, slice_mb, nights_of, n), streams)
        for n in range(nights)
    ]


def pack_week(rows, kinds, slice_mb, deadline, streams=S, nights=N_NIGHTS):
    """Place each full (largest first) on the first night that still packs
    under ``deadline``. Returns the night of each asset, or None."""
    change = [nightly_change(size, pct) for _, _, size, pct, _ in rows]
    order = sorted(
        (i for i, r in enumerate(rows) if r[1] in kinds), key=lambda i: (-rows[i][2], i)
    )
    # Each night starts with everybody's incremental.
    jobs = [sorted(change, reverse=True) for _ in range(nights)]
    work = [sum(change)] * nights
    where = [0] * len(rows)
    for i in order:
        mine = pieces(rows[i][2], rows[i][4], slice_mb)
        for n in range(nights):
            new_work = work[n] - change[i] + sum(mine)
            if new_work > deadline * streams:
                continue
            trial = list(jobs[n])
            trial.remove(change[i])
            trial = sorted(trial + mine, reverse=True)
            if fits_ffd(trial, streams, deadline):
                jobs[n], work[n], where[i] = trial, new_work, n
                break
        else:
            return None
    return where


def best_week(rows, kinds, slice_mb, streams=S, nights=N_NIGHTS) -> dict:
    """The smallest deadline the packer meets, bisected from the floor up."""
    floor, work, longest = week_floor(rows, kinds, slice_mb, streams, nights)
    where = pack_week(rows, kinds, slice_mb, floor, streams, nights)
    deadline = floor
    if where is None:
        lo, hi = floor + 1, sum(r[2] for r in rows)
        while lo < hi:
            mid = (lo + hi) // 2
            if pack_week(rows, kinds, slice_mb, mid, streams, nights) is None:
                lo = mid + 1
            else:
                hi = mid
        deadline = lo
        where = pack_week(rows, kinds, slice_mb, deadline, streams, nights)
    return {
        "floor": floor, "work": work, "longest": longest,
        "deadline": deadline, "proved": deadline == floor, "nights_of": where,
    }


def exact_week(rows, kinds, slice_mb, streams, nights) -> int:
    """The true min-max over every assignment, each night solved exactly.
    Small estates only: nights ** fulls assignments."""
    full_at = [i for i, r in enumerate(rows) if r[1] in kinds]
    memo: dict[tuple[int, ...], int] = {}
    best = None
    # The first full may sit on night 0 without loss: nights are alike.
    for tail in product(range(nights), repeat=max(0, len(full_at) - 1)):
        choice = (0,) + tail if full_at else ()
        nights_of = [0] * len(rows)
        for i, n in zip(full_at, choice):
            nights_of[i] = n
        worst = 0
        for n in range(nights):
            key = tuple(sorted(night_sizes(rows, kinds, slice_mb, nights_of, n)))
            if key not in memo:
                memo[key] = exact_makespan(list(key), streams)
            worst = max(worst, memo[key])
            if best is not None and worst >= best:
                break
        if best is None or worst < best:
            best = worst
    return best if best is not None else 0


def small_estates(count: int = 120, seed: int = SEED):
    """Seeded small problems for the exhaustive check: 4 to 7 assets, 2 or 3
    nights, 2 or 3 streams, sizes in the tens to hundreds of GB."""
    rng = random.Random(seed * 7 + 1)
    out = []
    for _ in range(count):
        n = rng.randint(4, 7)
        rows = []
        for i in range(n):
            kind = rng.choice(["vm", "db", "nas"])
            size = rng.randint(20, 400) * 1000
            if rng.random() < 0.25:
                size *= rng.randint(2, 5)      # a few jobs far larger than the rest
            rows.append((f"{kind}-{i + 1:03d}", kind, size, SHAPE[kind][3], SHAPE[kind][4]))
        out.append({
            "rows": rows,
            "nights": rng.choice([2, 3]),
            "streams": rng.choice([2, 3]),
            "mode": rng.choice(["every-asset", "nas-sliced"]),
        })
    return out


def small_nights(count: int = 400, seed: int = SEED):
    """Seeded single nights for LPT against the exact optimum."""
    rng = random.Random(seed * 11 + 5)
    return [
        ([rng.randint(1, 60) for _ in range(rng.randint(3, 11))], rng.choice([2, 3, 4]))
        for _ in range(count)
    ]


# --- change rates drawn at random ----------------------------------------------------


def overrun_trials(rows, kinds, slice_mb, nights_of, window_h, trials=600, cv=0.5,
                   seed=SEED, streams=S, rate=RATE_GB_H) -> list[int]:
    """Per night, the number of trials in which it runs past the window when
    every asset's change rate is scaled by its own lognormal factor (mean 1)."""
    rng = random.Random(seed)
    sigma2 = math.log(1.0 + cv * cv)
    mu, sigma = -sigma2 / 2.0, math.sqrt(sigma2)
    window_mb = window_h * rate * 1000
    over = [0] * N_NIGHTS
    for _ in range(trials):
        factor = [rng.lognormvariate(mu, sigma) for _ in rows]
        for n in range(N_NIGHTS):
            jobs: list[int] = []
            for (_, kind, size, pct, sliced), where, f in zip(rows, nights_of, factor):
                if kind in kinds and where == n:
                    jobs += pieces(size, sliced, slice_mb)
                else:
                    jobs.append(round(size * pct * f / 100))
            if longest_first(jobs, streams) > window_mb:
                over[n] += 1
    return over


# --- the tables --------------------------------------------------------------------


def hours(mb: float, rate: float = RATE_GB_H) -> float:
    return mb / 1000.0 / rate


def tables() -> dict:
    rows = estate()
    out: dict = {
        "totalMb": sum(r[2] for r in rows),
        "incrementalMb": sum(nightly_change(r[2], r[3]) for r in rows),
        "largest": {
            kind: sorted((r[2] for r in rows if r[1] == kind), reverse=True)[:3]
            for kind in SHAPE
        },
        "modes": {},
    }
    for mode, (kinds, sliced) in MODES.items():
        slice_mb = SLICE_MB if sliced else 0
        week = best_week(rows, kinds, slice_mb)
        # The proof is the packing itself: every night first-fits under the deadline.
        packed = all(
            fits_ffd(
                sorted(night_sizes(rows, kinds, slice_mb, week["nights_of"], n), reverse=True),
                S, week["deadline"],
            )
            for n in range(N_NIGHTS)
        )
        one = night_sizes(rows, kinds, slice_mb, [0] * len(rows), 0)
        lb, ub, lpt = bracket(one, S)
        out["modes"][mode] = {
            "floorMb": week["floor"], "workMb": week["work"], "longestMb": week["longest"],
            "optimumMb": week["deadline"], "proved": week["proved"],
            "everyNightPacks": packed,
            "oneNight": {"lowerMb": lb, "bestMb": ub, "lptMb": lpt},
        }
    kinds, _ = MODES["nas-sliced"]
    week = best_week(rows, kinds, SLICE_MB)
    out["overrunsAt2h75"] = overrun_trials(rows, kinds, SLICE_MB, week["nights_of"], 2.75)
    out["overrunsAt8h"] = overrun_trials(rows, kinds, SLICE_MB, week["nights_of"], 8.0, trials=100)
    return out


def main(argv: list[str]) -> int:
    t = tables()
    if "--json" in argv:
        print(json.dumps(t, indent=1))
        return 0
    print(f"Estate (seed {SEED}): {t['totalMb'] / 1e6:.3f} TB, "
          f"nightly incrementals {t['incrementalMb'] / 1e6:.3f} TB")
    for kind, top in t["largest"].items():
        print(f"  largest {kind}: " + ", ".join(f"{x / 1000:,.0f} GB" for x in top))
    print(f"\n{S} streams at {RATE_GB_H:g} GB/h each (estimates)\n")
    print(f"{'mode':<16}{'floor h':>9}{'work h':>8}{'job h':>8}{'optimum h':>11}"
          f"{'proved':>8}{'one night: lower / best / LPT h':>36}")
    for mode, m in t["modes"].items():
        o = m["oneNight"]
        print(f"{mode:<16}{hours(m['floorMb']):>9.4f}{hours(m['workMb']):>8.4f}"
              f"{hours(m['longestMb']):>8.4f}{hours(m['optimumMb']):>11.4f}"
              f"{str(m['proved']):>8}"
              f"{hours(o['lowerMb']):>16.4f} /{hours(o['bestMb']):>8.4f} /{hours(o['lptMb']):>8.4f}")
    print("\nNights past a 2.75 h window in 600 trials (NAS sliced, change rates "
          f"varied, CV 0.5): {t['overrunsAt2h75']}")
    print(f"Nights past an 8 h window in 100 trials: {t['overrunsAt8h']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
