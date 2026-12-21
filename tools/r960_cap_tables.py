#!/usr/bin/env python3
"""The DellPowerEdgeR960 power-cap tables, worked independently (DCI-253).

    python3 tools/r960_cap_tables.py            # print every table
    python3 tools/r960_cap_tables.py --json     # the same, as JSON

Imports nothing from the twin or from ``twinkit``: every constant is typed
here a second time on purpose, so ``DellPowerEdgeR960/backend/tests/
test_powercap_tool.py`` can compare the two. The method differs too. The
backend bisects on the service level and asks what each socket needs; this
script searches over how many watts the hot socket gets, hands the rest to
the other three in equal parts, and takes the best by ternary search, then
checks the answer against a brute-force lattice. The equal split's optimality
is checked by a lattice search over all four shares, not assumed.

All figures are estimates: 100 W static and 250 W dynamic a socket, a clock
floor of 0.4, a compute share of 0.45, and a hot socket with twice the load.
The interleaved memory term uses the twin's illustrative latency figures
(25% local and 90% local at a remote cost of 1.7).
"""

from __future__ import annotations

import json
import sys

N = 4
PS, DYN, XMIN = 100.0, 250.0, 0.4
A = 0.45
M = 1.0 - A
# Latency multiples, from first principles: p + (1 - p) * 1.7.
LAT_INTERLEAVED = 0.25 + 0.75 * 1.7   # 1.525
LAT_AWARE = 0.90 + 0.10 * 1.7         # 1.07
M_INTERLEAVED = M * LAT_INTERLEAVED / LAT_AWARE
HOT = 2.0

FULL = PS + DYN                # 350 W a socket
FLOOR = PS + DYN * XMIN ** 3   # 116 W a socket


def clock(watts: float) -> float:
    """Clock fraction on ``watts``, clamped to [XMIN, 1]. Found by bisection
    on the power law (the backend takes a cube root)."""
    if watts >= FULL:
        return 1.0
    if watts <= FLOOR:
        return XMIN
    lo, hi = XMIN, 1.0
    for _ in range(70):
        mid = (lo + hi) / 2
        if PS + DYN * mid * mid * mid <= watts:
            lo = mid
        else:
            hi = mid
    return lo


def rate(x: float, m: float = M) -> float:
    return 1.0 / (A / x + m)


def even_row(cap: float) -> dict:
    x = clock(cap / N)
    return {
        "cap": cap, "clock": x,
        "aware": rate(x),
        "interleaved": rate(x, M_INTERLEAVED),
        "interleavedOfOwnFull": rate(x, M_INTERLEAVED) / rate(1.0, M_INTERLEAVED),
    }


def hot_service(w_hot: float, w_other: float) -> float:
    return min(rate(clock(w_other)), rate(clock(w_hot)) / HOT)


def hot_best(cap: float) -> tuple[float, float]:
    """Best service for loads (1, 1, 1, 2) and the fewest watts the hot
    socket needs to reach it, by ternary search on the hot socket's watts.
    The first term of the min falls and the second rises with the hot
    socket's share, so the min is unimodal."""
    lo = max(FLOOR, cap - (N - 1) * FULL)
    hi = min(FULL, cap - (N - 1) * FLOOR)
    f = lambda w: hot_service(w, (cap - w) / (N - 1))
    a, b = lo, hi
    for _ in range(200):
        p, q = a + (b - a) / 3, b - (b - a) / 3
        if f(p) < f(q):
            a = p
        else:
            b = q
    best = f((a + b) / 2)
    # Fewest watts on the hot socket that still give `best`.
    lo2, hi2 = lo, (a + b) / 2
    for _ in range(70):
        mid = (lo2 + hi2) / 2
        if rate(clock(mid)) / HOT >= best - 1e-12:
            hi2 = mid
        else:
            lo2 = mid
    return best, hi2


def other_need(service: float) -> float:
    """Fewest watts a load-1 socket needs to give ``service`` (never below
    the floor)."""
    lo, hi = FLOOR, FULL
    if rate(XMIN) >= service:
        return FLOOR
    for _ in range(70):
        mid = (lo + hi) / 2
        if rate(clock(mid)) >= service:
            hi = mid
        else:
            lo = mid
    return hi


def hot_row(cap: float) -> dict:
    even = hot_service(cap / N, cap / N)
    best, w_hot = hot_best(cap)
    w_other = other_need(best)
    watts = [w_other] * (N - 1) + [w_hot]
    # Brute force: no 2 W lattice point for the hot socket does better.
    w = max(FLOOR, cap - (N - 1) * FULL)
    while w <= min(FULL, cap - (N - 1) * FLOOR) + 1e-9:
        assert hot_service(w, (cap - w) / (N - 1)) <= best + 1e-9, (cap, w)
        w += 2.0
    return {"cap": cap, "even": even, "byLoad": best, "watts": watts,
            "used": sum(watts), "gainPercent": 100 * (best / even - 1)}


def hold_point() -> float:
    """The smallest cap at which the by-load split still serves 1 / HOT."""
    lo, hi = N * FLOOR, N * FULL
    for _ in range(70):
        mid = (lo + hi) / 2
        if hot_best(mid)[0] >= 1.0 / HOT - 1e-12:
            hi = mid
        else:
            lo = mid
    return hi


def equal_split_is_best(cap: float, step: float = 5.0) -> tuple[float, float]:
    """Largest sum of rates and largest minimum rate over every split of
    ``cap`` on a ``step`` lattice, each as a ratio to the equal split's."""
    base = rate(clock(cap / N))
    k = int(round(cap / step))
    lo_k = int(FLOOR // step) + 1
    hi_k = int(FULL // step)
    best_sum, best_min = 0.0, 0.0
    at = {v: rate(clock(v * step)) for v in range(lo_k, hi_k + 1)}
    for i in range(lo_k, hi_k + 1):
        for j in range(i, hi_k + 1):
            for l in range(j, hi_k + 1):
                last = k - i - j - l
                if last < l or last > hi_k:
                    continue
                r = [at[v] for v in (i, j, l, last)]
                best_sum = max(best_sum, sum(r))
                best_min = max(best_min, min(r))
    return best_sum / (N * base), best_min / base


def cut_cost(a: float, ratio: float, from_w: float = 1400.0, to_w: float = 1000.0) -> tuple[float, float]:
    """Clock and lost share of rate for an even cap cut, with D / P_s =
    ``ratio`` and a full socket still at ``from_w / 4``."""
    full = from_w / N
    ps = full / (1 + ratio)
    d = full - ps
    share = to_w / N
    lo, hi = XMIN, 1.0
    for _ in range(70):
        mid = (lo + hi) / 2
        if ps + d * mid ** 3 <= share:
            lo = mid
        else:
            hi = mid
    x = lo
    return x, 1.0 - 1.0 / (a / x + (1 - a))


def crossing(target: float, ratio: float, lo: float = 0.2, hi: float = 0.7) -> float | None:
    """Compute share in [lo, hi] where the cut's cost equals ``target``, by
    bisection (the cost rises with the compute share); ``None`` outside."""
    if not cut_cost(lo, ratio)[1] <= target <= cut_cost(hi, ratio)[1]:
        return None
    for _ in range(70):
        mid = (lo + hi) / 2
        if cut_cost(mid, ratio)[1] < target:
            lo = mid
        else:
            hi = mid
    return hi


RATIOS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)


def tables() -> dict:
    sweep = [cut_cost(a / 100, r)[1] for a in range(20, 71) for r in RATIOS]
    return {
        "constants": {"ps": PS, "d": DYN, "xmin": XMIN, "a": A, "m": M,
                      "mInterleaved": M_INTERLEAVED, "hot": HOT,
                      "full": N * FULL, "floor": N * FLOOR},
        "even": [even_row(c) for c in (1400, 1200, 1000, 800, 700)],
        "hot": [hot_row(c) for c in (1400, 1200, 1000, 800, 700, 600)],
        "hold": hold_point(),
        "equalSplit": {str(c): equal_split_is_best(c) for c in (1000, 800, 700)},
        "sensitivity": [
            {"ratio": r, "clock": cut_cost(A, r)[0], "costPercent": 100 * cut_cost(A, r)[1],
             "at5": crossing(0.05, r), "at15": crossing(0.15, r)}
            for r in RATIOS
        ],
        "sweepCostPercent": [100 * min(sweep), 100 * max(sweep)],
    }


def main() -> None:
    t = tables()
    if "--json" in sys.argv[1:]:
        print(json.dumps(t, indent=1))
        return
    c = t["constants"]
    print(f"Estimates: P_s {c['ps']:g} W, D {c['d']:g} W, x_min {c['xmin']}, a {c['a']}, "
          f"m {c['m']:.2f}, m' {c['mInterleaved']:.4f}; four sockets {c['floor']:g} to {c['full']:g} W\n")
    print("Even load, equal split")
    print("  cap W  clock   NUMA-aware  interleaved  interleaved, of its own full clock")
    for r in t["even"]:
        print(f"  {r['cap']:5.0f}  {r['clock']:.3f}  {r['aware']:10.3f}  {r['interleaved']:11.3f}  "
              f"{100 * r['interleavedOfOwnFull']:6.1f} %")
    print("\nHot shard on socket 4, loads (1, 1, 1, 2)")
    print("  cap W  even    by load  watts by socket               used   gain")
    for r in t["hot"]:
        w = ", ".join(f"{v:.0f}" for v in r["watts"])
        print(f"  {r['cap']:5.0f}  {r['even']:.3f}  {r['byLoad']:.3f}    {w:28s}  {r['used']:5.0f}  {r['gainPercent']:5.1f} %")
    print(f"\nBy load holds full service down to {t['hold']:.1f} W")
    print("\nEqual split against every split on a 5 W lattice (best sum, best min, as ratios to equal)")
    for cap, (s, m) in t["equalSplit"].items():
        print(f"  {cap} W  {s:.6f}  {m:.6f}")
    print("\nSensitivity: cost of 1,400 -> 1,000 W, even load, NUMA-aware")
    print("  D/P_s  clock   cost at a=0.45  a where cost = 5 %  a where cost = 15 %")
    for r in t["sensitivity"]:
        f5 = "outside" if r["at5"] is None else f"{r['at5']:.3f}"
        f15 = "outside" if r["at15"] is None else f"{r['at15']:.3f}"
        print(f"  {r['ratio']:4.1f}   {r['clock']:.3f}  {r['costPercent']:6.1f} %        {f5:8s}            {f15}")
    lo, hi = t["sweepCostPercent"]
    print(f"  over a in [0.2, 0.7] and D/P_s in [1.5, 4]: {lo:.1f} % to {hi:.1f} %")


if __name__ == "__main__":
    main()
