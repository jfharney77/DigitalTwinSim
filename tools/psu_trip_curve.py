#!/usr/bin/env python3
"""A second, independent answer to DCI-273: when does a supply's over-power
protection trip on a graphics-card spike?

    python3 tools/psu_trip_curve.py            # the tables, as text
    python3 tools/psu_trip_curve.py --json     # the same numbers as JSON

``DellProMaxTowerT2/backend/app/spikes.py`` answers with closed forms. This
file shares no code with it, with the twin's engine or with ``twinkit``: it
imports only the standard library, types its own copy of the five builds,
and gets every number by stepping the differential equations forward in time
(forward Euler, 1 microsecond by default). ``tests/test_spikes.py`` in the
twin runs both and compares them.

What is stepped:

* the protection, as a first-order filter ``dy/dt = (P - y) / tau`` on output
  power, which trips when ``y`` passes ``k`` times the rating;
* a spike train, for 50 periods from the steady load, keeping the highest
  ``y`` seen and the highest in the last period;
* Intel's excursion test cycle, the same way;
* the 12 V output capacitance giving up a constant surplus power,
  ``C V dV/dt = -dP``.

The trip multiple is found by bisection on the spike height, each trial a
full run of the filter, so the closed form's algebra is not assumed.
"""

from __future__ import annotations

import argparse
import json
import math

#: (label, supply rating W, processor turbo W, card board power W). Typed
#: here on purpose; the twin's test checks they match its engine.
BUILDS = (
    ("360 W, Ultra 5 245 + RTX A1000", 360, 121, 50),
    ("360 W, Ultra 9 285 + RTX PRO 2000", 360, 182, 70),
    ("500 W, Ultra 9 285 + RTX PRO 4500", 500, 182, 200),
    ("750 W, Ultra 9 285K + RTX PRO 5000", 750, 250, 300),
    ("1500 W, Ultra 9 285K + RTX PRO 6000", 1500, 250, 600),
)
REST_W = 90
DT_MS = 0.001
COLUMNS_MS = (0.1, 1.0, 10.0, 100.0)

#: Intel ATX 3 design guide rev. 2.1a, Table 3-3:
#: (excursion ms, duty, percent for <= 450 W, percent for > 450 W).
ATX_ROWS = (
    (0.1, 0.05, 150.0, 200.0),
    (1.0, 0.08, 145.0, 180.0),
    (10.0, 0.125, 135.0, 160.0),
    (100.0, 0.25, 110.0, 120.0),
)


def run_filter(levels, tau_ms, start, dt_ms=DT_MS, stop_above=None):
    """Step the filter through ``levels``, a list of (watts, milliseconds).
    Returns (highest value seen, value at the end, time of first crossing of
    ``stop_above`` or None)."""
    y, peak, t, crossed = start, start, 0.0, None
    for watts, length in levels:
        steps = int(round(length / dt_ms))
        for _ in range(steps):
            y += (watts - y) * dt_ms / tau_ms
            t += dt_ms
            if y > peak:
                peak = y
            if stop_above is not None and crossed is None and y > stop_above:
                crossed = t
                return peak, y, crossed
    return peak, y, crossed


def base(cpu, gpu):
    return cpu + REST_W + gpu


def spike_peak(rating, cpu, gpu, multiple, d_ms, tau_ms, dt_ms=DT_MS):
    """What the protection sees at the end of one spike from steady load."""
    b = base(cpu, gpu)
    peak, _, _ = run_filter([(cpu + REST_W + multiple * gpu, d_ms)], tau_ms, b, dt_ms)
    return peak


def trips(rating, cpu, gpu, multiple, d_ms, k, tau_ms, dt_ms=DT_MS):
    return spike_peak(rating, cpu, gpu, multiple, d_ms, tau_ms, dt_ms) > k * rating


def trip_multiple(rating, cpu, gpu, d_ms, k=1.2, tau_ms=1.0, dt_ms=DT_MS):
    """The largest card multiple that survives one spike of ``d_ms``, by
    bisection on the height. None when even 10,000 times the card does not
    trip."""
    lo, hi = 1.0, 1e4
    if not trips(rating, cpu, gpu, hi, d_ms, k, tau_ms, dt_ms):
        return None
    if trips(rating, cpu, gpu, lo, d_ms, k, tau_ms, dt_ms):
        return 1.0
    for _ in range(48):
        mid = (lo + hi) / 2
        if trips(rating, cpu, gpu, mid, d_ms, k, tau_ms, dt_ms):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def critical_duration(rating, cpu, gpu, multiple, k=1.2, tau_ms=1.0, dt_ms=DT_MS,
                      horizon_ms=200.0):
    """How long a spike of this height lasts before the protection trips;
    None if it has not tripped after ``horizon_ms``."""
    b = base(cpu, gpu)
    _, _, crossed = run_filter([(cpu + REST_W + multiple * gpu, horizon_ms)], tau_ms, b,
                               dt_ms, stop_above=k * rating)
    return crossed


def train_peaks(rating, cpu, gpu, multiple, d_ms, period_ms, tau_ms=1.0, periods=50,
                dt_ms=DT_MS):
    """A card that spikes to ``multiple`` for ``d_ms`` in every ``period_ms``
    and rests low enough between spikes that its average stays at board
    power. The filter starts settled at the steady load, as it would when the
    train begins. Returns (highest filtered power over all ``periods``,
    highest over the last period alone).

    The two differ. The first spike lands on a filter that sits at the
    average, so it reaches the single-spike peak; after that the filter rides
    lower between spikes and the settled peak is smaller."""
    low = (period_ms - multiple * d_ms) / (period_ms - d_ms)
    if low < 0:
        raise ValueError("the spike alone exceeds the card's average")
    high_w = cpu + REST_W + multiple * gpu
    low_w = cpu + REST_W + low * gpu
    cycle = [(high_w, d_ms), (low_w, period_ms - d_ms)]
    overall, y, _ = run_filter(cycle * (periods - 1), tau_ms, base(cpu, gpu), dt_ms)
    last, _, _ = run_filter(cycle, tau_ms, y, dt_ms)
    return max(overall, last), last


def atx_test_peak(percent, d_ms, duty, tau_ms=1.0, periods=40, dt_ms=DT_MS):
    """Highest filtered power, as a multiple of rating, over Intel's test
    cycle: ``percent`` of rating for ``d_ms``, then a rest level chosen so the
    cycle's RMS power is the rating."""
    e = percent / 100.0
    rest = math.sqrt((1.0 - duty * e * e) / (1.0 - duty))
    period = d_ms / duty
    step = dt_ms if period * periods < 2000 else max(dt_ms, period / 20000)
    peak, _, _ = run_filter([(e, d_ms), (rest, period - d_ms)] * periods, tau_ms, rest, step)
    return peak


def droop_volts(surplus_w, d_ms, cap_uf, v0=12.0, dt_ms=0.0001):
    """Fall of the 12 V output while the capacitance alone supplies a
    constant surplus power, stepped from ``C V dV/dt = -P``."""
    v, c = v0, cap_uf * 1e-6
    for _ in range(int(round(d_ms / dt_ms))):
        v -= surplus_w * (dt_ms * 1e-3) / (c * v)
        if v <= 0:
            return v0
    return v0 - v


def tables(k=1.2, tau_ms=1.0):
    out = {"k": k, "tauMs": tau_ms, "builds": []}
    for label, rating, cpu, gpu in BUILDS:
        b = base(cpu, gpu)
        out["builds"].append({
            "label": label,
            "baseWatts": b,
            "loadPercent": 100.0 * b / rating,
            "tripMultiple": [trip_multiple(rating, cpu, gpu, d, k, tau_ms) for d in COLUMNS_MS],
            "criticalMs": [critical_duration(rating, cpu, gpu, h, k, tau_ms) for h in (2.0, 3.0)],
            "trainFirstPeakWatts": [train_peaks(rating, cpu, gpu, h, 0.1, 1.0, tau_ms)[0]
                                    for h in (2.0, 3.0)],
            "trainSettledPeakWatts": [train_peaks(rating, cpu, gpu, h, 0.1, 1.0, tau_ms)[1]
                                      for h in (2.0, 3.0)],
        })
    out["atxTestPeak"] = {
        "small": [atx_test_peak(low, d, duty, tau_ms) for d, duty, low, _ in ATX_ROWS],
        "large": [atx_test_peak(high, d, duty, tau_ms) for d, duty, _, high in ATX_ROWS],
    }
    out["droopVolts"] = {str(c): droop_volts(200.0, 0.1, c) for c in (2000, 3300, 4000)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--k", type=float, default=1.2, help="trip point, multiple of rating (estimate)")
    ap.add_argument("--tau", type=float, default=1.0, help="filter time constant, ms (estimate)")
    args = ap.parse_args()
    t = tables(args.k, args.tau)
    if args.json:
        print(json.dumps(t, indent=1))
        return 0
    fmt = lambda v, n=2: "never" if v is None else f"{v:.{n}f}"
    print(f"Protection: trips above {args.k} x rating through a {args.tau} ms filter (both estimates)\n")
    print("Largest card multiple that survives one spike of 0.1 / 1 / 10 / 100 ms:")
    for b in t["builds"]:
        print(f"  {b['label']:38s} load {b['loadPercent']:5.1f}%  "
              + "  ".join(f"{fmt(v):>6s}x" for v in b["tripMultiple"]))
    print("\nHow long a 2x and a 3x spike lasts before the trip, ms:")
    for b in t["builds"]:
        print(f"  {b['label']:38s} " + "  ".join(f"{fmt(v):>6s}" for v in b["criticalMs"]))
    print("\nA 0.1 ms spike every 1 ms at 2x and 3x: peak on the first spike, then once settled, W:")
    for b in t["builds"]:
        print(f"  {b['label']:38s} "
              + "  ".join(f"{v:7.1f}" for v in b["trainFirstPeakWatts"]) + "   |"
              + "  ".join(f"{v:7.1f}" for v in b["trainSettledPeakWatts"]))
    print("\nIntel's excursion test, peak the filter sees as a multiple of rating:")
    for name, key in (("<= 450 W column", "small"), ("> 450 W column", "large")):
        print(f"  {name:16s} " + "  ".join(f"{v:.3f}" for v in t["atxTestPeak"][key]))
    print("\n12 V droop for a 200 W surplus over 0.1 ms, by capacitance (uF): "
          + ", ".join(f"{c}: {v:.2f} V" for c, v in t["droopVolts"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
