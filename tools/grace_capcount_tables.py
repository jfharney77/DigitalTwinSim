#!/usr/bin/env python3
"""The NvidiaGraceCPU cap-or-count tables, worked independently (DCI-198).

    python3 tools/grace_capcount_tables.py

Imports nothing from the twin or from ``twinkit``: the constants are typed here
a second time on purpose, so ``test_capplan.py`` can compare the two. The clock
for N nodes is found by bisection and checked against a 0.001 GHz grid. The
node power is written in the reduced form ``x = f / 3``, where
``P = 190 + (14/3) x (4 + 5x)^2 + 32 u``.
"""

from __future__ import annotations

BUDGET, SLOTS = 20_000, 48
NODE_YEAR = 8_000.0
WATT_YEAR = 0.15 * 8760 / 1000 * 1.3


def thr(x: float, m: float, additive: bool) -> float:
    return x * m / (x + m) if additive else min(x, m)


def power(f: float, m: float, additive: bool) -> float:
    x = f / 3
    return 190 + 14 * x * (4 + 5 * x) ** 2 / 3 + 32 * thr(x, m, additive) / m


def clock(n: int, m: float, additive: bool) -> float:
    share = BUDGET / n
    if power(3.0, m, additive) <= share:
        return 3.0
    lo, hi = 1.5, 3.0
    while hi - lo > 1e-12:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if power(mid, m, additive) <= share else (lo, mid)
    grid = max(k / 1000 for k in range(1500, 3001) if power(k / 1000, m, additive) <= share)
    assert grid <= lo < grid + 0.001 + 1e-9, (n, m, lo, grid)
    return lo


def row(n: int, m: float, additive: bool = False, f: float | None = None) -> dict:
    f = clock(n, m, additive) if f is None else f
    watts = power(f, m, additive)
    total = n * thr(f / 3, m, additive)
    return {"n": n, "f": f, "node": watts, "rack": n * watts, "t": total,
            "cost": (n * NODE_YEAR + WATT_YEAR * n * watts) / total}


def break_even(a: dict, b: dict) -> float:
    return WATT_YEAR * (a["rack"] / a["t"] - b["rack"] / b["t"]) / (b["n"] / b["t"] - a["n"] / a["t"])


def energy_optimal(m: float, additive: bool) -> float:
    return min((k / 1000 for k in range(1500, 3001)),
               key=lambda f: power(f, m, additive) / thr(f / 3, m, additive))


def main() -> None:
    for title, m, counts in (("Compute-bound (m = 2.0), roofline", 2.0, (34, 36, 40, 44, 48)),
                             ("Memory-bound (m = 0.4), roofline", 0.4, (33, 40, 48)),
                             ("Memory-bound (m = 0.4), additive", 0.4, (33, 48)),
                             ("Compute-bound (m = 2.0), additive", 2.0, (34, 48))):
        additive = title.endswith("additive")
        print(title)
        for n in counts:
            r = row(n, m, additive)
            print(f"  N={n}  f={r['f']:.3f}  node={r['node']:.1f}  rack={r['rack']:.0f}"
                  f"  T={r['t']:.2f}  cost={r['cost']:.0f}")
        a, b = row(counts[0], m, additive), row(SLOTS, m, additive)
        print(f"  gain {100 * (b['t'] / a['t'] - 1):+.1f} %, cost {100 * (b['cost'] / a['cost'] - 1):+.1f} %,"
              f" energy-optimal {energy_optimal(m, additive):.3f} GHz")
        if abs(b["n"] / b["t"] - a["n"] / a["t"]) > 1e-9:
            print(f"  48 nodes are cheaper per unit below ${break_even(a, b):,.0f} a node-year")
    slow = row(33, 0.4, f=1.5)
    saving = (row(33, 0.4)["rack"] - slow["rack"]) * WATT_YEAR
    print(f"33 memory-bound nodes at 1.5 GHz: {slow['rack']:.0f} W, ${saving:,.0f} a year saved")


if __name__ == "__main__":
    main()
