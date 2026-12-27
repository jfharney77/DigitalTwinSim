#!/usr/bin/env python3
"""DCI-378, second implementation: the S5448F-ON upgrade window, recomputed.

Shares no code with ``DellPowerSwitchS5448F/backend/app/plan.py`` and takes a
different road to every number, so an error in one is unlikely to be copied
into the other:

* no closed forms: every expectation E[(X - a)+] is the integral of the
  survival function from a upward, by Simpson's rule in log space;
* no first-order condition: the best timer is found by a golden-section
  search on the numerically integrated cost;
* the second leaf's hour is found by trying every ordered pair of hours.

``DellPowerSwitchS5448F/backend/tests/test_plan.py`` compares the two.

    python3 tools/vlt_window_tables.py            # the tables in spec_window.md
    python3 tools/vlt_window_tables.py --gross    # the catalog spec's own model
"""

from __future__ import annotations

import argparse
from math import cos, erfc, exp, log, pi, sqrt

# Typed here on purpose (the test checks them against the engine).
ONE_LEAF = 6 * 400 / 1000  # Tb/s of spine uplinks on one leaf
BOTH = 2 * ONE_LEAF
FIXED_S = 335.0  # half-capacity seconds in the trace besides the timer
DEFAULT_D = 90.0
CV = 0.30
MEDIAN = 40.0
LOG_SD = 0.6
KAPPA = 20.0
D_MIN, D_MAX = 5.0, 600.0
SOAK = 1
NIGHT = 12  # two starts under this many hours apart count as one night


def demand(hour: int) -> float:
    return 2.0 + 1.2 * cos(2 * pi * (hour - 15) / 24)


def tail(z: float) -> float:
    """Upper tail of the standard normal."""
    return 0.5 * erfc(z / sqrt(2))


def survival(x: float, median: float, sd: float) -> float:
    return 1.0 if x <= 0 else tail(log(x / median) / sd)


def mean_excess(a: float, median: float, sd: float, n: int = 4000) -> float:
    """E[(X - a)+] = integral of P(X > x) for x from a up, X lognormal.

    With x = e^y the integrand is P(X > e^y) e^y; Simpson on n intervals up
    to 14 log-sd above the median, past which the rest is below 1e-40."""
    top = log(median) + 14 * sd
    if a <= 0:
        return median * exp(sd * sd / 2)
    lo = log(a)
    if lo >= top:
        return 0.0
    h = (top - lo) / n
    total = 0.0
    for i in range(n + 1):
        y = lo + i * h
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        total += w * survival(exp(y), median, sd) * exp(y)
    return total * h / 3


def rate_excess(mean: float, cap: float) -> float:
    sd = sqrt(log(1 + CV * CV))
    return mean_excess(cap, mean / sqrt(1 + CV * CV), sd)


def waiting_rate(mean: float, gross: bool) -> float:
    """Tb/s that waits because of the upgrade. ``gross`` is the catalog
    spec's version, which also charges what waits with both leaves up."""
    one = rate_excess(mean, ONE_LEAF)
    return one if gross else one - rate_excess(mean, BOTH)


def parts(mean, excess, d, median=MEDIAN, sd=LOG_SD, fixed=FIXED_S):
    return excess * (fixed + d), 0.5 * mean * mean_excess(d, median, sd)


def cost(mean, excess, d, kappa=KAPPA, median=MEDIAN, sd=LOG_SD, fixed=FIXED_S):
    deferred, dropped = parts(mean, excess, d, median, sd, fixed)
    return deferred + kappa * dropped


def best_timer(mean, excess, kappa=KAPPA, median=MEDIAN, sd=LOG_SD, lo=D_MIN, hi=D_MAX):
    """Golden-section search; the cost is convex in d, so it is unimodal."""
    g = (sqrt(5) - 1) / 2
    f = lambda d: cost(mean, excess, d, kappa, median, sd)
    a, b = lo, hi
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = f(c), f(d)
    while b - a > 1e-4:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = f(d)
    x = (a + b) / 2
    if hi - x < 1e-3:
        return hi, "ceiling"
    if x - lo < 1e-3:
        return lo, "floor"
    return x, "none"


def hour_row(hour, gross=False, fixed=FIXED_S, kappa=KAPPA, median=MEDIAN, sd=LOG_SD):
    mean = demand(hour)
    excess = waiting_rate(mean, gross)
    d, clamp = best_timer(mean, excess, kappa, median, sd)
    deferred, dropped = parts(mean, excess, d, median, sd, fixed)
    d90, x90 = parts(mean, excess, DEFAULT_D, median, sd, fixed)
    return {
        "hour": hour,
        "demand": mean,
        "excess_gbps": excess * 1000,
        "d": d,
        "clamp": clamp,
        "p_not_ready": survival(d, median, sd),
        "deferred": deferred,
        "dropped": dropped,
        "cost": deferred + kappa * dropped,
        "default_deferred": d90,
        "default_dropped": x90,
        "default_cost": d90 + kappa * x90,
    }


def tables(gross=False, fixed=FIXED_S, kappa=KAPPA, median=MEDIAN, sd=LOG_SD):
    rows = [hour_row(h, gross, fixed, kappa, median, sd) for h in range(24)]
    best = min(range(24), key=lambda h: (rows[h]["cost"], h))
    # Every ordered pair of hours, leaf B first, in one night.
    pairs = []
    for b in range(24):
        for a in range(24):
            gap = (a - b) % 24
            if SOAK + 1 <= gap < NIGHT:
                pairs.append((rows[b]["cost"] + rows[a]["cost"], gap, b, a))
    total, gap, b, a = min(pairs)
    return {
        "rows": rows,
        "best": best,
        "same_night": {"b": b, "a": a, "gap": gap, "cost": total},
        "default_p": survival(DEFAULT_D, median, sd),
        "default_blackhole_s": mean_excess(DEFAULT_D, median, sd),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gross", action="store_true", help="the catalog spec's model: gross excess, 300 s fixed")
    args = ap.parse_args()
    fixed = 300.0 if args.gross else FIXED_S
    t = tables(gross=args.gross, fixed=fixed)
    print(f"P(T_s > 90 s) = {t['default_p']:.4%}   E[(T_s - 90)+] = {t['default_blackhole_s']:.4f} s")
    print("hour  demand  excess   d*      clamp    P(Ts>d*)   waited   dropped  cost      at 90 s")
    for r in t["rows"]:
        print(
            f"{r['hour']:02d}:00 {r['demand']:6.3f} {r['excess_gbps']:8.2f} {r['d']:7.1f} "
            f"{r['clamp']:8s} {r['p_not_ready']:9.3e} {r['deferred']:8.3f} {r['dropped']:8.4f} "
            f"{r['cost']:9.4f} {r['default_cost']:9.3f}"
        )
    rows = t["rows"]
    peak = max(range(24), key=lambda h: rows[h]["demand"])
    print(f"best hour {t['best']:02d}:00, peak {peak:02d}:00")
    print(f"peak / best at d*: {rows[peak]['cost'] / rows[t['best']]['cost']:.0f}")
    print(f"peak / best at 90 s: {rows[peak]['default_cost'] / rows[t['best']]['default_cost']:.2f}")
    s = t["same_night"]
    print(f"same night: B {s['b']:02d}:00, A {s['a']:02d}:00, cost {s['cost']:.4f}")
    print("kappa  d* at peak  cost at peak")
    for k in (5, 10, 20, 50, 100):
        r = hour_row(peak, args.gross, fixed, kappa=float(k))
        print(f"{k:5d} {r['d']:10.1f} {r['cost']:12.2f}")


if __name__ == "__main__":
    main()
