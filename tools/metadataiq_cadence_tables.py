#!/usr/bin/env python3
"""Recompute DellPowerScaleMetadataIQ's export-cadence tables without the backend (DCI-328).

    python3 tools/metadataiq_cadence_tables.py           # the tables, as text
    python3 tools/metadataiq_cadence_tables.py --json    # the same, as JSON
    python3 tools/metadataiq_cadence_tables.py --slow    # also the 1,440-minute Poisson check

This file imports nothing from ``DellPowerScaleMetadataIQ/backend`` and shares
no code with ``app/cadence.py``. Where the backend has a closed form, this file
simulates, and where the backend searches, this file searches another way:

1. **Unique changes.** The backend evaluates ``U(T)``. This file also draws
   the change events (``random.Random(7)``) on a real hot set and counts the
   distinct entries hit.
2. **Age of one cluster's part of the index.** The backend says the age is
   uniform on ``[D, D + P]``. This file walks a list of landing times and
   samples 200,000 query times.
3. **The smallest period inside a job budget.** The backend bisects. This file
   iterates ``P = c0 / (beta - U(P) / (P X))`` to a fixed point.
4. **The period a weight picks.** The backend narrows a bracket. This file
   scans a 0.01-minute grid.
5. **The fleet's age.** The backend integrates piecewise. This file samples
   200,000 query times (and 200,000 random phase triples) with seed 7.
6. **The burst.** The backend steps through ticks. This file runs a small
   event loop on a 0.01-minute clock and reads the index's age off it.

Thousands of entries and minutes throughout. Every input that is not the
twin's own constant is an estimate, listed in ``ESTIMATES``.
"""

from __future__ import annotations

import json
import math
import random
import sys

SEED = 7
SAMPLES = 200_000

# The twin's illustrative constants (engine.py), retyped here on purpose.
X = 3_000.0   # entries exported per minute, thousands
C0 = 3.0      # fixed minutes per cycle
P_DELL = 30   # Dell's example schedule, minutes
NEW_SHARE = 0.2   # one change in five makes a new entry

# id: (name, entries k, changes k/min, hot share h, hot entries H k)
SITES = {
    "c1": ("ams-prod", 420_000, 5, 0.6, 500),
    "c2": ("aus-media", 260_000, 8, 0.5, 2_000),
    "c3": ("sgp-archive", 930_000, 2, 0.3, 50),
}
INGEST = 1_500.0  # documents the index host takes per minute, thousands (estimate)

ESTIMATES = [
    ("hot share and hot set, ams-prod", "0.6 of changes on 500 k entries", "estimate"),
    ("hot share and hot set, aus-media", "0.5 of changes on 2,000 k entries", "estimate"),
    ("hot share and hot set, sgp-archive", "0.3 of changes on 50 k entries", "estimate"),
    ("index host ingest", "1,500 k documents a minute", "estimate"),
    ("a tick that fires during a cycle", "skipped", "assumption; Dell's paper does not say"),
    ("burst", "every ams-prod entry, once, before the next tick", "estimate"),
    ("export rate, cycle overhead, change rates", "3,000 k/min, 3 min, 5/8/2 k/min", "the twin's illustrative values"),
]


def unique(site: str, minutes: float) -> float:
    _, _, r, h, hot = SITES[site]
    return hot * (1.0 - math.exp(-h * r * minutes / hot)) + (1.0 - h) * r * minutes


def unique_drawn(site: str, minutes: int, rng: random.Random) -> float:
    """Count distinct entries by drawing every change event. Cold changes each
    hit a new entry; hot ones land on one of H entries at random."""
    _, _, r, h, hot = SITES[site]
    events = r * minutes * 1000
    slots = hot * 1000
    seen = bytearray(slots)
    distinct = 0
    for _ in range(events):
        if rng.random() < h:
            i = int(rng.random() * slots)
            if not seen[i]:
                seen[i] = 1
                distinct += 1
        else:
            distinct += 1
    return distinct / 1000.0


def duration(site: str, period: float) -> float:
    return C0 + unique(site, period) / X


def sampled_age(site: str, period: float, rng: random.Random) -> tuple[float, float]:
    """Mean and worst age over SAMPLES query times, read off landing times."""
    d = duration(site, period)
    horizon = 400
    landings = [(k * period + d, k * period) for k in range(horizon + 2)]
    total = worst = 0.0
    for _ in range(SAMPLES):
        t = rng.uniform(2 * period, horizon * period)
        k = int((t - d) // period)
        while landings[k + 1][0] <= t:
            k += 1
        while landings[k][0] > t:
            k -= 1
        age = t - landings[k][1]
        total += age
        worst = max(worst, age)
    return total / SAMPLES, worst


def min_period(site: str, beta: float) -> float:
    p = C0 / beta
    for _ in range(200):
        p = C0 / (beta - unique(site, p) / (p * X))
    return p


def objective(site: str, period: float, weight: float) -> float:
    d = duration(site, period)
    return d + period / 2 + weight * d / period


def best_period(site: str, weight: float) -> float:
    grid = [i / 100 for i in range(100, 144_001)]
    return min(grid, key=lambda p: objective(site, p, weight))


def fleet_sampled(period: float, phases, rng: random.Random) -> tuple[float, float]:
    ds = [duration(s, period) for s in SITES]
    total = worst = 0.0
    for _ in range(SAMPLES):
        t = rng.uniform(0, period)
        ph = phases if phases is not None else [rng.uniform(0, period) for _ in SITES]
        age = max(d + (t - p - d) % period for d, p in zip(ds, ph))
        total += age
        worst = max(worst, age)
    return total / SAMPLES, worst


def burst_run(site: str, period: int, burst_k: float, horizon: int) -> dict:
    """An event loop on a 0.01-minute clock: one site, one burst before the
    first tick, a tick that finds the job busy is skipped."""
    _, entries, r, _, _ = SITES[site]
    step = 0.01
    indexed_snapshot = 0.0   # the index reflects this snapshot
    last_snapshot = 0.0
    busy_until = None
    pending_snapshot = None
    skipped, cycles, worst_age, worst_at = [], [], 0.0, 0.0
    burst_pending = burst_k
    n = int(round(horizon / step))
    for i in range(1, n + 1):
        t = i * step
        if busy_until is not None and t >= busy_until - 1e-9:
            indexed_snapshot = pending_snapshot
            busy_until = pending_snapshot = None
        if i % int(round(period / step)) == 0:
            if busy_until is not None:
                skipped.append(round(t))
            else:
                span = t - last_snapshot
                changed = unique(site, span)
                if burst_pending:
                    changed = min(burst_pending + changed, entries + NEW_SHARE * r * span)
                    burst_pending = 0.0
                took = C0 + changed / X
                cycles.append({"at": round(t), "span": round(span), "entries_k": changed,
                               "minutes": took, "lands": t + took})
                last_snapshot = pending_snapshot = t
                busy_until = t + took
        age = t - indexed_snapshot
        if age > worst_age:
            worst_age, worst_at = age, t
    return {"skipped": skipped, "cycles": cycles, "worst_age": worst_age, "worst_at": worst_at}


def tables(slow: bool = False) -> dict:
    out: dict = {"estimates": ESTIMATES}

    rng = random.Random(SEED)
    spans = [30, 240, 1_440]
    out["unique_ratio"] = {
        s: {t: unique(s, t) / (SITES[s][2] * t) for t in spans} for s in SITES
    }
    drawn_spans = spans if slow else spans[:2]
    out["unique_drawn"] = {
        s: {t: unique_drawn(s, t, rng) for t in drawn_spans} for s in SITES
    }
    out["unique_formula"] = {s: {t: unique(s, t) for t in spans} for s in SITES}

    periods = [5, 15, 30, 60, 120]
    out["periods"] = {
        p: {
            s: {
                "d": duration(s, p),
                "mean": duration(s, p) + p / 2,
                "worst": duration(s, p) + p,
                "share": duration(s, p) / p,
            }
            for s in SITES
        }
        for p in periods
    }
    rng = random.Random(SEED)
    out["sampled_age_30"] = {s: sampled_age(s, P_DELL, rng) for s in SITES}

    out["budget"] = {b: {s: min_period(s, b) for s in SITES} for b in (0.05, 0.10, 0.20)}
    out["weight"] = {
        w: {"closed_form": math.sqrt(2 * w * C0), **{s: best_period(s, w) for s in SITES}}
        for w in (50, 150, 450)
    }

    rng = random.Random(SEED)
    third = P_DELL / 3
    out["fleet"] = {
        "aligned": fleet_sampled(P_DELL, [0.0, 0.0, 0.0], rng),
        "independent": fleet_sampled(P_DELL, None, rng),
        "staggered": fleet_sampled(P_DELL, [0.0, third, 2 * third], rng),
    }
    d_max = max(duration(s, P_DELL) for s in SITES)
    out["fleet_closed_form"] = {
        "aligned": d_max + P_DELL / 2,
        "independent": d_max + 3 * P_DELL / 4,
        "staggered": d_max + 5 * P_DELL / 6,
    }
    arriving = sum(unique(s, P_DELL) for s in SITES)
    out["host"] = {
        "arriving_k": arriving,
        "minutes": arriving / INGEST,
        "ratio": arriving / (INGEST * P_DELL),
    }

    entries, rate = SITES["c1"][1], SITES["c1"][2]
    run = burst_run("c1", P_DELL, float(entries), 240)
    lands = run["cycles"][0]["lands"]
    last_whole = math.ceil(lands) - 1
    missing = entries + NEW_SHARE * rate * last_whole
    spec_count = entries + unique("c1", last_whole)
    linear = rate * last_whole
    out["burst"] = {
        **run,
        "lands": lands,
        "last_whole_minute": last_whole,
        "missing_k": missing,
        "spec_additive_k": spec_count,
        "linear_k": linear,
        "times_too_low": missing / linear,
    }
    return out


def _print(t: dict) -> None:
    def name(s):
        return SITES[s][0]

    print("Unique / raw changes (closed form), and distinct entries drawn event by event")
    for s in SITES:
        row = "  ".join(f"T={k}: {v:.3f}" for k, v in t["unique_ratio"][s].items())
        drawn = "  ".join(
            f"T={k}: {v:,.1f} k drawn, {t['unique_formula'][s][k]:,.1f} k formula"
            for k, v in t["unique_drawn"][s].items()
        )
        print(f"  {name(s):12} {row}\n  {'':12} {drawn}")
    print("\nPeriod, cycle minutes D, mean age, worst age, job share")
    for p, rows in t["periods"].items():
        ds = [r["d"] for r in rows.values()]
        means = [r["mean"] for r in rows.values()]
        worst = [r["worst"] for r in rows.values()]
        share = [r["share"] for r in rows.values()]
        print(f"  P={p:>3}  D {min(ds):.2f}-{max(ds):.2f}  mean {min(means):.1f}-{max(means):.1f}"
              f"  worst {min(worst):.1f}-{max(worst):.1f}  share {100*min(share):.1f}-{100*max(share):.1f}%")
    print("\nSampled age at P=30 (mean, worst), 200,000 query times, seed 7")
    for s, (m, w) in t["sampled_age_30"].items():
        print(f"  {name(s):12} {m:.2f}  {w:.2f}")
    print("\nSmallest period inside a job budget")
    for b, rows in t["budget"].items():
        print(f"  beta={b:.2f}  " + "  ".join(f"{name(s)} {v:.2f}" for s, v in rows.items()))
    print("\nPeriod a weight picks (0.01-minute grid) beside sqrt(2 w c0)")
    for w, rows in t["weight"].items():
        print(f"  w={w:>3}  closed form {rows['closed_form']:.2f}  "
              + "  ".join(f"{name(s)} {rows[s]:.2f}" for s in SITES))
    print("\nFleet age at P=30 (mean, worst), sampled, beside the equal-D closed form")
    for k, (m, w) in t["fleet"].items():
        print(f"  {k:12} {m:.2f}  {w:.2f}   closed form {t['fleet_closed_form'][k]:.2f}")
    h = t["host"]
    print(f"\nAligned arrival: {h['arriving_k']:.1f} k documents, {h['minutes']:.2f} min at the "
          f"assumed ingest, ratio {h['ratio']:.4f}")
    b = t["burst"]
    print(f"\nBurst on ams-prod: first cycle {b['cycles'][0]['entries_k']:,.1f} k entries, "
          f"{b['cycles'][0]['minutes']:.2f} min, lands at {b['lands']:.2f}")
    print(f"  skipped ticks {b['skipped']}; next cycle at {b['cycles'][1]['at']} over "
          f"{b['cycles'][1]['span']} min takes {b['cycles'][1]['minutes']:.2f} min")
    print(f"  worst age {b['worst_age']:.2f} min at {b['worst_at']:.2f}")
    print(f"  at minute {b['last_whole_minute']}: missing {b['missing_k']:,.0f} k "
          f"(spec's additive count {b['spec_additive_k']:,.0f} k), rate x age {b['linear_k']:,.0f} k, "
          f"{b['times_too_low']:.1f} times too low")
    print("\nEstimates")
    for what, value, basis in t["estimates"]:
        print(f"  {what}: {value} ({basis})")


def main(argv: list[str]) -> int:
    t = tables(slow="--slow" in argv)
    if "--json" in argv:
        print(json.dumps(t, indent=1, default=str))
    else:
        _print(t)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
