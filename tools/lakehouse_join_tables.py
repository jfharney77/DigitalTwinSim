#!/usr/bin/env python3
"""Recompute DellDataLakehouse's join-plan tables without the backend (DCI-398).

    python3 tools/lakehouse_join_tables.py           # the tables, as text
    python3 tools/lakehouse_join_tables.py --json    # the same, as JSON

This file imports nothing from ``DellDataLakehouse/backend`` and shares no code
with ``app/joins.py``: the inputs are typed here a second time, from the tables'
sizes at rest, and the traffic is counted a different way. ``joins.py`` uses the
closed forms ``(W-1)/W * size`` and ``(W-1) * size``. This file deals every
relation out over ``W`` workers and adds up, worker pair by worker pair, the
bytes whose sender and receiver differ. ``backend/tests/test_joins.py`` loads
this file and compares every plan to the byte.

All arithmetic is exact: integers and ``fractions.Fraction``, bytes not floats.
1 GB is 10**9 bytes, as in the twin's ledger.
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from itertools import product

GB = 10**9
MB = 10**6

# --- inputs, typed here independently of the backend ------------------------------
WORKERS = 4

# Rows at rest and what reaches the engine's join (the trace's own figures).
ORDERS_ROWS = 24_000_000_000 * 3 // 36        # 3 of 36 monthly partitions
CUSTOMERS_ROWS = 40_000_000 * 1 // 5          # region = 'EMEA', one in five
RETURNS_ROWS = 600_000_000 * 1 // 10          # reason = 'damaged', one in ten

# Bytes per row as each relation enters the join.
WIDTH = {"orders": 24, "customers": 40, "returns": 8, "intermediate": 32}
ROWS = {"orders": ORDERS_ROWS, "customers": CUSTOMERS_ROWS, "returns": RETURNS_ROWS}

HASH_OVERHEAD = 24                            # bytes per build row, an estimate
MEMORY_PER_NODE = 19_200_000_000              # 30% of an assumed 64 GB heap
DEFAULT_CAP = 100 * MB                        # Trino's default broadcast cap
SPILL_FANOUT = 16                             # partitions per spill pass, an estimate


def first_join_rows(second_table: str) -> int:
    """Rows out of ``orders JOIN <table>``."""
    if second_table == "customers":
        return ORDERS_ROWS * 1 // 5           # one order in five has an EMEA customer
    return RETURNS_ROWS * 3 // 36             # one damaged return in twelve is on a kept order


FINAL_ROWS = RETURNS_ROWS * 3 // 36 * 1 // 5


# --- traffic, counted pair by pair -------------------------------------------------

def crossing_partitioned(size: int, workers: int) -> Fraction:
    """Each worker holds ``size / W`` and deals it evenly to all ``W`` workers by
    join key. Count what lands on a different worker."""
    total = Fraction(0)
    for sender in range(workers):
        held = Fraction(size, workers)
        for receiver in range(workers):
            if receiver != sender:
                total += held / workers
    return total


def crossing_broadcast(size: int, workers: int) -> Fraction:
    """Each worker sends everything it holds of the build side to every other."""
    total = Fraction(0)
    for sender in range(workers):
        held = Fraction(size, workers)
        for receiver in range(workers):
            if receiver != sender:
                total += held
    return total


def passes(build: Fraction, memory: int, fanout: int) -> int:
    """Rounds of splitting by ``fanout`` until one piece fits in ``memory``."""
    count, piece = 0, build
    while piece > memory:
        piece = piece / fanout
        count += 1
    return count


def one_join(probe, build, how: str, workers: int, memory: int, hot_share: Fraction | None):
    (p_name, p_rows, p_width), (b_name, b_rows, b_width) = probe, build
    p_size, b_size = p_rows * p_width, b_rows * b_width
    table = b_rows * (b_width + HASH_OVERHEAD)
    if how == "broadcast":
        wire = crossing_broadcast(b_size, workers)
        held = Fraction(table)
    else:
        wire = crossing_partitioned(p_size, workers) + crossing_partitioned(b_size, workers)
        held = table * (hot_share if hot_share is not None else Fraction(1, workers))
    spill = passes(held, memory, SPILL_FANOUT)
    return {
        "probe": p_name, "build": b_name, "distribution": how,
        "build_wire_bytes": b_size, "net_bytes": wire, "build_bytes_per_worker": held,
        "spill_passes": spill, "spill_io_bytes": 2 * spill * (p_size + b_size),
        "probe_rows": p_rows,
    }


def plan(second: str, third: str, how1: str, how2: str, workers: int = WORKERS,
         memory: int = MEMORY_PER_NODE, hot_share: Fraction | None = None) -> dict:
    """``(orders JOIN second) JOIN third`` with the two distributions given. The
    build side of each join is the input with fewer bytes."""
    orders = ("orders", ORDERS_ROWS, WIDTH["orders"])
    a = (second, ROWS[second], WIDTH[second])
    probe, build = (orders, a) if a[1] * a[2] <= orders[1] * orders[2] else (a, orders)
    step1 = one_join(probe, build, how1, workers, memory, hot_share)

    mid = ("intermediate", first_join_rows(second), WIDTH["intermediate"])
    b = (third, ROWS[third], WIDTH[third])
    probe, build = (mid, b) if b[1] * b[2] <= mid[1] * mid[2] else (b, mid)
    step2 = one_join(probe, build, how2, workers, memory, hot_share)

    peak = step1["build_bytes_per_worker"] + step2["build_bytes_per_worker"]
    return {
        "order": ["orders", second, third],
        "distributions": [how1, how2],
        "steps": [step1, step2],
        "intermediate_rows": mid[1],
        "intermediate_bytes": mid[1] * mid[2],
        "out_rows": FINAL_ROWS,
        "net_bytes": step1["net_bytes"] + step2["net_bytes"],
        "probe_rows": step1["probe_rows"] + step2["probe_rows"],
        "peak_bytes_per_worker": peak,
        "fits": peak <= memory,
    }


def all_plans(**kw) -> list[dict]:
    out = []
    for second, third in (("customers", "returns"), ("returns", "customers")):
        for how1, how2 in product(("partitioned", "broadcast"), repeat=2):
            out.append(plan(second, third, how1, how2, **kw))
    return out


def break_even_build(probe_bytes: int, workers: int) -> Fraction:
    """The build size at which broadcast and partitioned send the same."""
    return Fraction(probe_bytes, workers - 1)


def broadcast_row_limit(memory: int, width: int) -> int:
    """Most build rows one worker's memory holds, hash table and all."""
    return memory // (width + HASH_OVERHEAD)


def tables() -> dict:
    return {
        "workers": WORKERS,
        "relations": {k: {"rows": ROWS[k], "bytes": ROWS[k] * WIDTH[k]} for k in ROWS},
        "plans": all_plans(),
        "break_even_build_bytes": break_even_build(ORDERS_ROWS * WIDTH["orders"], WORKERS),
        "broadcast_row_limit": broadcast_row_limit(MEMORY_PER_NODE, WIDTH["returns"]),
        "over_default_cap": {k: ROWS[k] * WIDTH[k] > DEFAULT_CAP for k in ROWS},
    }


def _plain(value):
    if isinstance(value, Fraction):
        return int(value) if value.denominator == 1 else float(value)
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def main() -> int:
    t = tables()
    if "--json" in sys.argv:
        print(json.dumps(_plain(t), indent=1))
        return 0
    g = lambda b: f"{float(Fraction(b) / GB):g} GB"  # noqa: E731
    for name, r in t["relations"].items():
        print(f"{name:10} {r['rows'] // MB:>6,} M rows  {g(r['bytes'])}")
    print(f"break-even build against orders: {g(t['break_even_build_bytes'])}")
    print(f"broadcast row limit for returns: {t['broadcast_row_limit'] // MB:,} M rows")
    print()
    for p in t["plans"]:
        s1, s2 = p["steps"]
        print(f"{' > '.join(p['order']):30} {s1['distribution']:11} {s2['distribution']:11} "
              f"mid {p['intermediate_rows'] // MB:>4} M rows  wire {g(p['net_bytes']):>9}  "
              f"probe {p['probe_rows'] // MB:>5,} M  "
              f"build/worker {g(s1['build_bytes_per_worker'])} + {g(s2['build_bytes_per_worker'])}"
              f"  (join 2 builds {s2['build']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
