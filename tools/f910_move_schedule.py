#!/usr/bin/env python3
"""A second, independent reckoning of DellPowerScaleF910's move planner (DCI-243).

``DellPowerScaleF910/backend/app/move_plan.py`` uses closed forms: a stripe
formula for write amplification, ``ln(100) S / (1 - rho - phi)`` for the 99th
percentile, and an hour-by-hour walk. This script shares no code with it and
gets the same answers another way, so a slip in either shows up as a
disagreement (``backend/tests/test_move_plan.py`` compares them):

* write amplification by laying a stripe out unit by unit on the nodes;
* the 99th percentile by bisecting the response-time distribution, and
  again by simulating the queue customer by customer (Lindley's recursion,
  seeded), which also tests the claim that the tail is exponential;
* the schedule by stepping whole minutes with whole gigabytes;
* the bursty case by simulating a two-phase hyperexponential service time,
  which shows how good the planner's ln(100) heuristic is away from M/M/1.

Every input is typed here again on purpose, with the same labels as the
backend: the F910's 2 x 100 GbE back end is Dell's; LOW and MEDIUM are Dell's
"10 percent or less" and "30 percent or less" of Job Engine resources, read
as shares of the bottleneck; everything else is an assumption.

    python3 tools/f910_move_schedule.py            # the tables
    python3 tools/f910_move_schedule.py --json     # the same, as JSON
    python3 tools/f910_move_schedule.py --simulate # add the queue simulations

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys

# --- inputs (typed again, not imported) -----------------------------------------

SOURCE_NODES = 4          # F600 nodes in the pool the data leaves
TARGET_NODES = 3          # F910 nodes in the pool it lands on
UNITS_PER_NODE = 2        # +2d:1n: at most two stripe units on a node
PARITY_UNITS = 2
READ_GBPS_PER_NODE = 4    # assumption
WRITE_GBPS_PER_NODE = 6   # assumption
SERVICE_US = 500          # assumption: 0.5 ms mean read service, microseconds
MOVE_GB = 90_000          # 90 TB, decimal
SHARES = (("LOW", 10), ("MEDIUM", 30), ("HIGH", 60))  # percent of the bottleneck
PORT_GBPS = 100 / 8       # one 100 GbE port, GB/s
PORTS = 2


def client_load_percent(clock_hour: int) -> int:
    """Assumption: 10% by night, 45% in the working day, 30% between."""
    if clock_hour >= 22 or clock_hour < 6:
        return 10
    if 9 <= clock_hour < 18:
        return 45
    return 30


# --- write amplification, by laying out one stripe --------------------------------


def stripe_layout(nodes: int) -> list[tuple[int, str]]:
    """One stripe as (node, kind) units: two on every node, the last two
    parity. Checked for the property that defines +2d:1n."""
    units = [(n, "data") for n in range(nodes) for _ in range(UNITS_PER_NODE)]
    for i in range(1, PARITY_UNITS + 1):
        units[-i] = (units[-i][0], "parity")
    # Losing any one node must remove no more units than there is parity.
    for n in range(nodes):
        assert sum(1 for node, _ in units if node == n) <= PARITY_UNITS
    return units


def amplification(nodes: int = TARGET_NODES) -> float:
    units = stripe_layout(nodes)
    data = sum(1 for _, kind in units if kind == "data")
    return len(units) / data


def full_speed_gbps() -> float:
    read_side = SOURCE_NODES * READ_GBPS_PER_NODE
    write_side = TARGET_NODES * WRITE_GBPS_PER_NODE / amplification()
    return read_side if read_side < write_side else write_side


# --- the 99th percentile, two ways -------------------------------------------------


def p99_by_bisection(load_percent: float, service_us: float = SERVICE_US) -> float:
    """Milliseconds. Solve P(T <= t) = 0.99 for an M/M/1 queue, whose
    response time has distribution 1 - exp(-(mu - lambda) t)."""
    if load_percent >= 100:
        return math.inf
    mu = 1.0 / service_us                  # per microsecond
    lam = mu * load_percent / 100.0
    lo, hi = 0.0, service_us
    while 1.0 - math.exp(-(mu - lam) * hi) < 0.99:
        hi *= 2.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if 1.0 - math.exp(-(mu - lam) * mid) < 0.99:
            lo = mid
        else:
            hi = mid
    return hi / 1000.0


def simulate_p99(load_percent: float, *, cv2: float = 1.0, customers: int = 400_000,
                 seed: int = 910, service_us: float = SERVICE_US) -> float:
    """Milliseconds. One first-come-first-served server, Poisson arrivals,
    measured customer by customer with Lindley's recursion
    ``W' = max(0, W + S - A)``. ``cv2 = 1`` is exponential service (M/M/1);
    above 1 the service time is a balanced two-phase hyperexponential with
    that squared coefficient of variation.
    """
    rng = random.Random(seed)
    lam = (load_percent / 100.0) / service_us
    if cv2 == 1.0:
        def service() -> float:
            return rng.expovariate(1.0 / service_us)
    else:
        p = 0.5 * (1.0 + math.sqrt((cv2 - 1.0) / (cv2 + 1.0)))
        rate_a = 2.0 * p / service_us
        rate_b = 2.0 * (1.0 - p) / service_us

        def service() -> float:
            return rng.expovariate(rate_a if rng.random() < p else rate_b)
    wait = 0.0
    seen: list[float] = []
    warm = customers // 20
    for i in range(customers + warm):
        s = service()
        if i >= warm:
            seen.append(wait + s)
        wait = max(0.0, wait + s - rng.expovariate(lam))
    seen.sort()
    return seen[int(0.99 * len(seen))] / 1000.0


# --- the schedule, minute by minute ------------------------------------------------


def level_for(clock_hour: int, target_ms: float) -> tuple[str, int]:
    """The highest share whose bisected p99 is at or under the target."""
    chosen = ("PAUSED", 0)
    for name, share in SHARES:
        if p99_by_bisection(client_load_percent(clock_hour) + share) <= target_ms + 1e-9:
            chosen = (name, share)
    return chosen


def walk(start_hour: int = 22, target_ms: float = 5.0, *, rule: str = "greedy",
         rebuild: tuple[int, int] | None = None, horizon_days: int = 7) -> dict:
    """Step whole minutes until the gigabytes are moved.

    ``rule``: ``greedy``; a level name to hold; ``LOW@day`` or ``MEDIUM@night``
    to hold a level inside one band only. ``rebuild`` is (start minute,
    minutes) of a forced pause. GB per minute at share s% is
    ``full speed x 60 x s / 100``.
    """
    per_minute_full = full_speed_gbps() * 60.0
    moved = 0.0
    worst = 0.0
    broke = False
    paused = 0
    for minute in range(horizon_days * 24 * 60):
        clock_hour = (start_hour + minute // 60) % 24
        if rule == "greedy":
            name, share = level_for(clock_hour, target_ms)
        elif "@" in rule:
            name, band = rule.split("@")
            night = clock_hour >= 22 or clock_hour < 6
            day = 9 <= clock_hour < 18
            inside = night if band == "night" else day
            share = dict(SHARES)[name] if inside else 0
        else:
            share = dict(SHARES)[rule]
        if rebuild is not None and rebuild[0] <= minute < rebuild[0] + rebuild[1]:
            share = 0
        if share == 0:
            paused += 1
            continue
        latency = p99_by_bisection(client_load_percent(clock_hour) + share)
        worst = max(worst, latency)
        broke = broke or latency > target_ms + 1e-9
        step = per_minute_full * share / 100.0
        if moved + step >= MOVE_GB - 1e-6:
            total_min = minute + (MOVE_GB - moved) / step
            clock = int(start_hour * 60 + total_min + 1e-6)
            return {
                "finished": True,
                "total_h": total_min / 60.0,
                "finishes_at": f"{clock // 60 % 24:02d}:{clock % 60:02d}",
                "finish_day": clock // (24 * 60),
                "breaks_target": broke,
                "worst_p99_ms": worst,
                "paused_h": paused / 60.0,
            }
        moved += step
    return {"finished": False, "total_h": None, "finishes_at": None, "finish_day": None,
            "breaks_target": broke, "worst_p99_ms": worst, "paused_h": paused / 60.0}


def all_plans(start_hour: int = 22, target_ms: float = 5.0) -> dict[str, dict]:
    fail = (3 * 60, 6 * 60)
    return {
        "greedy": walk(start_hour, target_ms),
        "dell-default": walk(start_hour, target_ms, rule="LOW"),
        "high": walk(start_hour, target_ms, rule="HIGH"),
        "low-by-day": walk(start_hour, target_ms, rule="LOW@day"),
        "drive-fails": walk(start_hour, target_ms, rebuild=fail),
        "drive-fails-night-only": walk(start_hour, target_ms, rule="MEDIUM@night", rebuild=fail),
    }


def bursty_load_limit(cv2: float, target_ms: float) -> float:
    """Total load at which ln(100) times the Pollaczek-Khinchine mean response
    equals the target, found by bisection on the load."""
    def tail(load: float) -> float:
        mean_us = SERVICE_US * (1.0 + load * (1.0 + cv2) / (2.0 * (1.0 - load)))
        return math.log(100.0) * mean_us / 1000.0
    if tail(0.0) > target_ms:
        return 0.0
    lo, hi = 0.0, 1.0 - 1e-12
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if tail(mid) <= target_ms:
            lo = mid
        else:
            hi = mid
    return lo


def report(start_hour: int, target_ms: float, simulate: bool) -> dict:
    full = full_speed_gbps()
    out = {
        "amplification": amplification(),
        "full_speed_gbps": full,
        "per_target_node_backend_gbps": full * amplification() / TARGET_NODES,
        "backend_gbps_per_node": PORT_GBPS * PORTS,
        "levels": {
            name: {"gbps": full * share / 100.0,
                   "hours": MOVE_GB / (full * share / 100.0) / 3600.0}
            for name, share in SHARES
        },
        "p99_ms": {
            "night+MEDIUM": p99_by_bisection(10 + 30),
            "shoulder+LOW": p99_by_bisection(30 + 10),
            "day alone": p99_by_bisection(45),
            "night+HIGH": p99_by_bisection(10 + 60),
            "day+LOW": p99_by_bisection(45 + 10),
        },
        "plans": all_plans(start_hour, target_ms),
        "load_limit": {"cv2=1": bursty_load_limit(1.0, target_ms),
                       "cv2=4": bursty_load_limit(4.0, target_ms)},
    }
    if simulate:
        limit4 = bursty_load_limit(4.0, target_ms)
        out["simulated_p99_ms"] = {
            "M/M/1 at 40%": simulate_p99(40),
            "M/M/1 at 70%": simulate_p99(70),
            "cv2=4 at 40%": simulate_p99(40, cv2=4.0),
            f"cv2=4 at the heuristic limit ({limit4:.3f})": simulate_p99(100 * limit4, cv2=4.0),
            "cv2=4 at 20% (night + LOW)": simulate_p99(20, cv2=4.0),
        }
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--start", type=int, default=22)
    ap.add_argument("--target", type=float, default=5.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--simulate", action="store_true")
    args = ap.parse_args(argv)
    data = report(args.start, args.target, args.simulate)
    if args.json:
        print(json.dumps(data, indent=1))
        return 0
    print(f"write amplification {data['amplification']:.2f}, full speed "
          f"{data['full_speed_gbps']:.1f} GB/s (estimate)")
    for name, row in data["levels"].items():
        print(f"  {name:<7} {row['gbps']:5.2f} GB/s  {row['hours']:6.2f} h for 90 TB")
    for name, ms in data["p99_ms"].items():
        print(f"  p99 {name:<14} {ms:6.2f} ms")
    for name, row in data["plans"].items():
        if row["finished"]:
            print(f"  {name:<24} {row['total_h']:6.2f} h, ends {row['finishes_at']} "
                  f"day +{row['finish_day']}, worst p99 {row['worst_p99_ms']:.2f} ms"
                  f"{', over target' if row['breaks_target'] else ''}")
        else:
            print(f"  {name:<24} does not finish in a week")
    for name, value in data["load_limit"].items():
        print(f"  load limit {name}: {value:.3f}")
    for name, ms in data.get("simulated_p99_ms", {}).items():
        print(f"  simulated p99, {name}: {ms:.2f} ms")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
