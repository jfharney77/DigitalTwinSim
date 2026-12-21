#!/usr/bin/env python3
"""DCI-268, second implementation: the drive-health model, from scratch.

Imports nothing from ``twinkit`` or from any backend. Where
``DellPowerScaleH710/backend/app/drivehealth.py`` uses closed forms, this
file builds the chain's generator matrix and solves linear systems
(stationary mix, chance of failing before end of life), and it runs a seeded
event simulation of one chassis under each policy (seed 268).

    python3 tools/h710_smart_backtest.py              # tables and simulation
    python3 tools/h710_smart_backtest.py --quick      # tables only
    python3 tools/h710_smart_backtest.py --fit DIR    # fit rates to daily CSVs

``--fit`` reads Backblaze-format daily files (date, serial_number, failure,
smart_5_raw, smart_187_raw, smart_188_raw, smart_197_raw, smart_198_raw) and
estimates the five rates from time spent in each state. It has been checked
only against days generated from the model itself (``self_test``). It has
NOT been run on Backblaze's published data, so every rate the twin serves is
the calibration below, not a fit.
"""

from __future__ import annotations

import csv
import glob
import math
import os
import random
import sys

HIT, FALSE_ALARM = 0.767, 0.042  # Backblaze, read 2026-12-19
N = 60
D = 0.20           # decommission rate, estimate
SPLIT, FASTER = 5.0, 10.0  # estimates
R_PLANNED, V_WASTED = 0.1, 0.5  # estimates


def rates(p: float) -> dict:
    """Solve the five unknowns from the fractions, the fleet rate and the
    two estimates, by stating each constraint as a residual and checking it."""
    pg = FALSE_ALARM / (SPLIT + 1)
    pf = FALSE_ALARM - pg
    ph = 1 - FALSE_ALARM
    lh = p * (1 - HIT) / ph
    lf = p * HIT / (pf + FASTER * pg)
    lg = FASTER * lf
    b = pg * (lg + D) / pf                     # G balance
    a = pf * (lf + b + D) / ph                 # F balance
    return dict(p=p, ph=ph, pf=pf, pg=pg, lh=lh, lf=lf, lg=lg, a=a, b=b)


def solve(m: list[list[float]], y: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(y)
    aug = [row[:] + [y[i]] for i, row in enumerate(m)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(aug[r][c]))
        aug[c], aug[piv] = aug[piv], aug[c]
        for r in range(n):
            if r != c:
                f = aug[r][c] / aug[c][c]
                aug[r] = [x - f * z for x, z in zip(aug[r], aug[c])]
    return [aug[i][n] / aug[i][i] for i in range(n)]


def slot_mix(k: dict, policy: str) -> list[float]:
    """Stationary share of a bay's time in H, F, G. A bay always holds a
    drive: failure, end of life and retirement all put a clean one in."""
    a, b, lf, lg = k["a"], k["b"], k["lf"], k["lg"]
    if policy == "any-flag":
        return [1.0, 0.0, 0.0]
    leave_f = lf + b + D
    if policy == "growth":
        # H -> F at a; F -> H at lf + D + b (a growing drive is retired at once).
        m = [[-a, leave_f], [1.0, 1.0]]
        h, f = solve(m, [0.0, 1.0])
        return [h, f, 0.0]
    leave_g = lg + D
    m = [[a, -leave_f, 0.0], [0.0, b, -leave_g], [1.0, 1.0, 1.0]]
    return solve(m, [0.0, 0.0, 1.0])


def absorb(k: dict) -> tuple[float, float]:
    """P(fails before end of life) from F and from G, by first-step analysis
    as a 2 x 2 linear system."""
    lf, lg, b = k["lf"], k["lg"], k["b"]
    m = [[lf + b + D, -b], [0.0, lg + D]]
    xf, xg = solve(m, [lf, lg])
    return xf, xg


def policy(k: dict, name: str) -> dict:
    h, f, g = slot_mix(k, name)
    xf, xg = absorb(k)
    unplanned = N * (h * k["lh"] + f * k["lf"] + g * k["lg"])
    if name == "wait":
        retire, good = 0.0, 0.0
    elif name == "growth":
        retire = N * f * k["b"]
        good = retire * xg
    else:
        retire = N * h * k["a"]
        good = retire * xf
    return dict(unplanned=unplanned, retire=retire, good=good, needless=retire - good)


def cost(row: dict, u: float) -> float:
    return row["unplanned"] * (1 + u) + row["good"] * (1 + R_PLANNED) + row["needless"] * (V_WASTED + R_PLANNED)


def cross(k: dict, first: str, second: str) -> float:
    """Bisect the u at which two policies cost the same."""
    g = lambda u: cost(policy(k, first), u) - cost(policy(k, second), u)
    lo, hi = 0.0, 50.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if (g(mid) > 0) == (g(lo) > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def simulate(k: dict, name: str, years: float, seed: int) -> dict:
    """One chassis, bay by bay, event by event."""
    rng = random.Random(seed)
    count = dict(unplanned=0, retire=0, flags=0)
    time_in = [0.0, 0.0, 0.0]
    for _ in range(N):
        t, state = 0.0, 0
        while t < years:
            if state == 0:
                moves = [("fail", k["lh"]), ("flag", k["a"]), ("eol", D)]
            elif state == 1:
                moves = [("fail", k["lf"]), ("grow", k["b"]), ("eol", D)]
            else:
                moves = [("fail", k["lg"]), ("eol", D)]
            total = sum(r for _, r in moves)
            dt = rng.expovariate(total)
            time_in[state] += min(dt, years - t)
            t += dt
            if t >= years:
                break
            pick, acc = rng.random() * total, 0.0
            for what, r in moves:
                acc += r
                if pick < acc:
                    break
            if what == "fail":
                count["unplanned"] += 1
                state = 0
            elif what == "eol":
                state = 0
            elif what == "flag":
                count["flags"] += 1
                if name == "any-flag":
                    count["retire"] += 1
                    state = 0
                else:
                    state = 1
            else:  # grow
                if name == "growth":
                    count["retire"] += 1
                    state = 0
                else:
                    state = 2
    total_time = sum(time_in)
    return dict(unplanned=count["unplanned"] / years, retire=count["retire"] / years,
                mix=[x / total_time for x in time_in])


def two_more(window_h: float, p: float, speeds: list[float]) -> float:
    """Chance at least two of the other drives fail in the window, with each
    drive its own Bernoulli trial (no Poisson step)."""
    q = [1 - math.exp(-s * p / 8760 * window_h) for s in speeds]
    none = math.prod(1 - x for x in q)
    one = sum(x * math.prod(1 - y for j, y in enumerate(q) if j != i) for i, x in enumerate(q))
    return 1 - none - one


# --- fitting daily snapshots ------------------------------------------------------

FLAG_COLS = ("smart_5_raw", "smart_187_raw", "smart_188_raw", "smart_197_raw", "smart_198_raw")
GROW_COLS = ("smart_5_raw", "smart_197_raw", "smart_198_raw")


def fit(days: list[dict[str, dict]]) -> dict:
    """``days`` is one dict per day: serial -> {failure, the five raw
    counters}. Returns yearly rates from time spent in each state. A drive's
    first seven days are left out: its seven-day growth is not known yet."""
    span = {"H": 0, "F": 0, "G": 0}
    fails = {"H": 0, "F": 0, "G": 0}
    hf = fg = 0
    past: dict[str, list[tuple]] = {}
    state_was: dict[str, str] = {}
    for day in days:
        for serial, row in day.items():
            vals = tuple(int(row.get(c) or 0) for c in FLAG_COLS)
            grow = tuple(int(row.get(c) or 0) for c in GROW_COLS)
            hist = past.setdefault(serial, [])
            hist.append(grow)
            if len(hist) > 8:
                hist.pop(0)
            if len(hist) < 8:
                continue  # growth over seven days is not defined yet
            if not any(vals):
                state = "H"
            elif any(now > then for now, then in zip(grow, hist[0])):
                state = "G"
            else:
                state = "F"
            before = state_was.get(serial)
            if before == "H" and state != "H":
                hf += 1
            if before == "F" and state == "G":
                fg += 1
            span[state] += 1
            if int(row.get("failure") or 0):
                fails[state] += 1
            state_was[serial] = state
    yr = lambda n, s: 365.0 * n / span[s] if span[s] else float("nan")
    return dict(lh=yr(fails["H"], "H"), lf=yr(fails["F"], "F"), lg=yr(fails["G"], "G"),
                a=yr(hf, "H"), b=yr(fg, "F"), drive_days=sum(span.values()),
                failures=sum(fails.values()))


def read_days(directory: str) -> list[dict[str, dict]]:
    out = []
    for path in sorted(glob.glob(os.path.join(directory, "*.csv"))):
        with open(path, newline="") as fh:
            out.append({row["serial_number"]: row for row in csv.DictReader(fh)})
    return out


def synthetic_days(k: dict, drives: int, n_days: int, seed: int) -> list[dict[str, dict]]:
    """Daily snapshots drawn from the model itself, for ``self_test``. A
    growing drive's pending-sector count rises every day."""
    rng = random.Random(seed)
    per_day = lambda r: 1 - math.exp(-r / 365.0)
    fleet = []
    for i in range(drives):
        # Start from the waiting fleet's own mix, or the first years are all clean.
        x = rng.random()
        state = 0 if x < k["ph"] else 1 if x < k["ph"] + k["pf"] else 2
        fleet.append(dict(state=state, r5=int(state > 0), r197=0, serial=f"S{i}"))
    serial = drives
    days = []
    for _ in range(n_days):
        today = {}
        for slot in fleet:
            s = slot["state"]
            lam = (k["lh"], k["lf"], k["lg"])[s]
            failed = rng.random() < per_day(lam)
            if s == 2:
                slot["r197"] += 1
            today[slot["serial"]] = dict(failure=int(failed), smart_5_raw=slot["r5"], smart_187_raw=0,
                                         smart_188_raw=0, smart_197_raw=slot["r197"], smart_198_raw=0)
            if failed or rng.random() < per_day(D):
                serial += 1
                slot.update(state=0, r5=0, r197=0, serial=f"S{serial}")
            elif s == 0 and rng.random() < per_day(k["a"]):
                slot.update(state=1, r5=1)
            elif s == 1 and rng.random() < per_day(k["b"]):
                slot.update(state=2)
        days.append(today)
    return days


def self_test(seed: int = 268, drives: int = 5000, n_days: int = 1000) -> dict:
    k = rates(0.015)
    return fit(synthetic_days(k, drives=drives, n_days=n_days, seed=seed))


def main(argv: list[str]) -> int:
    if "--fit" in argv:
        directory = argv[argv.index("--fit") + 1]
        got = fit(read_days(directory))
        print(f"{got['drive_days']:,} drive days, {got['failures']} failures")
        for key in ("lh", "lf", "lg", "a", "b"):
            print(f"  {key}: {got[key]:.4f} per year")
        return 0
    for p in (0.015, 0.0157):
        k = rates(p)
        xf, xg = absorb(k)
        print(f"\nfleet rate {p:.2%}: lh {k['lh']:.5f} lf {k['lf']:.4f} lg {k['lg']:.4f} "
              f"a {k['a']:.5f} b {k['b']:.4f}; fails before end of life: F {xf:.3f} G {xg:.3f}")
        print(f"  waiting fleet's mix by linear solve: {[round(x, 4) for x in slot_mix(k, 'wait')]}")
        for name in ("wait", "growth", "any-flag"):
            row = policy(k, name)
            line = f"  {name:9s} unplanned {row['unplanned']:.3f} retire {row['retire']:.3f} needless {row['needless']:.3f}"
            if "--quick" not in argv:
                sim = simulate(k, name, 4000.0, 268)
                line += f"   simulated {sim['unplanned']:.3f} / {sim['retire']:.3f}"
            print(line)
        print(f"  growth beats waiting above u = {cross(k, 'growth', 'wait'):.3f}; "
              f"any flag beats waiting above {cross(k, 'any-flag', 'wait'):.3f}; "
              f"any flag beats growth above {cross(k, 'any-flag', 'growth'):.3f}")
        for w in (8.0, 24e6 / 200 / 3600, 72.0):
            print(f"  window {w:5.1f} h: {two_more(w, p, [1.0] * 59):.2e} per failure; "
                  f"lot of 15 at x10 {two_more(w, p, [1.0] * 45 + [10.0] * 14):.2e}; "
                  f"whole chassis at x10 {two_more(w, p, [10.0] * 59):.2e}")
    if "--quick" not in argv:
        got = self_test()
        print(f"\nself-test of the fit on {got['drive_days']:,} synthetic drive days "
              f"({got['failures']} failures): " + ", ".join(f"{key} {got[key]:.4f}" for key in ("lh", "lf", "lg", "a", "b")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
