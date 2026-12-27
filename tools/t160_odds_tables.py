#!/usr/bin/env python3
"""Recompute DellPowerEdgeT160's outage odds without the backend (DCI-368).

    python3 tools/t160_odds_tables.py           # the tables, as text
    python3 tools/t160_odds_tables.py --json    # the same, as JSON

This file imports nothing from ``DellPowerEdgeT160/backend`` and shares no
code with ``app/odds.py``. The backend integrates the wait over the week in
closed form, piece by piece. This file gets the same figures three other ways:

1. **Enumeration.** It walks the calendar for a fault in the middle of each of
   the week's 10,080 minutes, the way a person would with a diary: is this a
   working day, is it before the cut-off, which day is the request, which day
   is the one after. The on-site wait is found by stepping forward a minute at
   a time until somebody is in. Waits are exact ``Fraction`` hours. Because
   every rule changes on a whole minute and the wait is a straight line in
   between, the mean over the 10,080 midpoints equals the integral exactly,
   and so does every share whose threshold is a whole number of minutes. The
   shortest and longest waits are half a minute inside the true bounds, and
   the median is within a minute.
2. **A seeded Monte Carlo over fault times** (``random.Random(368)``, one
   million draws), as the spec asks. It is a sample: it agrees to a fraction
   of a percent, not exactly, and is labelled so.
3. **A seeded Monte Carlo over whole five-year histories**
   (``random.Random(3685)``), which draws the faults themselves and looks for
   an outage over 24 hours. It checks the thinned-Poisson formula the backend
   uses for the tail, and counts the histories with two or more faults, which
   the formula leaves out.

The failure rates, the calendar and the repair hours are typed in again here
from ``spec_odds.md``. All of them are estimates.
"""

from __future__ import annotations

import json
import math
import random
import sys
from fractions import Fraction

MINUTES_PER_DAY = 1440
MINUTES_PER_WEEK = 7 * MINUTES_PER_DAY

# --- the calendar, typed in again --------------------------------------------

WORKING = (True, True, True, True, True, False, False)   # Monday first
CUTOFF_MIN = 17 * 60
ARRIVAL_MIN = 13 * 60
OPEN_MIN, CLOSE_MIN = 8 * 60, 17 * 60


def is_working(day: int) -> bool:
    return WORKING[day % 7]


def working_day_after(day: int) -> int:
    day += 1
    while not is_working(day):
        day += 1
    return day


def nbd_wait_minutes(fault: Fraction) -> Fraction:
    """Minutes from a fault (minutes after Monday 00:00) to the part."""
    day = int(fault // MINUTES_PER_DAY)
    minute_of_day = fault - day * MINUTES_PER_DAY
    if is_working(day) and minute_of_day < CUTOFF_MIN:
        request_day = day
    else:
        request_day = working_day_after(day)
    arrival = working_day_after(request_day) * MINUTES_PER_DAY + ARRIVAL_MIN
    return arrival - fault


def staffed(minute: int) -> bool:
    """Is somebody in during the minute that starts at ``minute``?"""
    day, minute_of_day = divmod(minute, MINUTES_PER_DAY)
    return is_working(day) and OPEN_MIN <= minute_of_day < CLOSE_MIN


def on_site_wait_minutes(minute: int) -> Fraction:
    """A fault in the middle of ``minute``: step forward until somebody is
    in. Zero if they already are."""
    if staffed(minute):
        return Fraction(0)
    steps = 1
    while not staffed(minute + steps):
        steps += 1
    return Fraction(steps) - Fraction(1, 2)


def enumerate_waits() -> dict[str, list[Fraction]]:
    """Hours of wait for a fault at the middle of each minute of the week."""
    nbd, on_site = [], []
    for minute in range(MINUTES_PER_WEEK):
        nbd.append(nbd_wait_minutes(Fraction(2 * minute + 1, 2)) / 60)
        on_site.append(on_site_wait_minutes(minute) / 60)
    return {"nbd": nbd, "on-site": on_site, "four-hour": [Fraction(4)] * MINUTES_PER_WEEK}


def share_over(waits: list[Fraction], hours) -> Fraction:
    x = Fraction(hours)
    return Fraction(sum(1 for w in waits if w > x), len(waits))


def stats(waits: list[Fraction]) -> dict:
    ordered = sorted(waits)
    n = len(ordered)
    return {
        "mean": sum(ordered, Fraction(0)) / n,
        "median": (ordered[n // 2 - 1] + ordered[n // 2]) / 2,
        "min": ordered[0],
        "max": ordered[-1],
        "over_23": share_over(ordered, 23),
        "over_24": share_over(ordered, 24),
        "over_48": share_over(ordered, 48),
    }


# --- a sample of fault times (labelled Monte Carlo) --------------------------

WAIT_SEED = 368
WAIT_DRAWS = 1_000_000


def sample_waits(draws: int = WAIT_DRAWS, seed: int = WAIT_SEED) -> dict[str, dict[str, float]]:
    """Seeded Monte Carlo over fault times. A sample, not the answer."""
    rng = random.Random(seed)
    nbd, on_site = [], []
    for _ in range(draws):
        t = rng.random() * MINUTES_PER_WEEK
        day = int(t // MINUTES_PER_DAY)
        minute_of_day = t - day * MINUTES_PER_DAY
        request = day if (is_working(day) and minute_of_day < CUTOFF_MIN) else working_day_after(day)
        nbd.append((working_day_after(request) * MINUTES_PER_DAY + ARRIVAL_MIN - t) / 60.0)
        if is_working(day) and OPEN_MIN <= minute_of_day < CLOSE_MIN:
            on_site.append(0.0)
        else:
            opens = day if (is_working(day) and minute_of_day < OPEN_MIN) else working_day_after(day)
            on_site.append((opens * MINUTES_PER_DAY + OPEN_MIN - t) / 60.0)
    out = {}
    for name, waits in (("nbd", nbd), ("on-site", on_site)):
        waits.sort()
        out[name] = {
            "mean": sum(waits) / draws,
            "median": waits[draws // 2],
            "min": waits[0],
            "max": waits[-1],
            "over_23": sum(1 for w in waits if w > 23) / draws,
            "over_24": sum(1 for w in waits if w > 24) / draws,
            "over_48": sum(1 for w in waits if w > 48) / draws,
        }
    return out


# --- rates and repair hours, typed in again (all estimates) -------------------

HOURS_PER_YEAR = 8760
AFR = {"power supply": 0.010, "processor": 0.001, "system board": 0.005, "drive": 0.015}
ROOM_C, CLOSET_C, CLOSET_HOURS, SUPPLY_Q10 = 22, 38, 300, 2.0
WORK = {"power supply": 1.0, "processor": 1.0, "system board": 2.0}
DRIVE_SWAP, RESTORE, REBUILD, MOVE = 0.5, 6.0, 6.0, 2.0
LONG_HOURS = 24


def supply_factor() -> float:
    hot = SUPPLY_Q10 ** ((CLOSET_C - ROOM_C) / 10)
    return 1 + CLOSET_HOURS * (hot - 1) / HOURS_PER_YEAR


def rate(part: str) -> float:
    return AFR[part] * (supply_factor() if part == "power supply" else 1.0)


#: build id: (policy, lone data drives that are single points, mirrored)
BUILDS = {
    "as-traced": ("next-business-day", 0, True),
    "one-drive": ("next-business-day", 1, False),
    "spare-on-shelf": ("spare-on-shelf", 0, True),
    "four-hour": ("four-hour", 0, True),
    "closet-a4": ("next-business-day", 0, True),
    "all-doubled": ("spare-on-shelf", 0, True),
    "second-server": ("second-server", 0, True),
}


def single_points(build: str) -> list[tuple[str, str, float]]:
    """(part, which wait, hours of outage after the wait) for each part
    whose failure stops the build."""
    policy, lone_drives, _ = BUILDS[build]
    points = []
    for part in ("power supply", "processor", "system board"):
        if policy == "four-hour":
            points.append((part, "four-hour", WORK[part]))
        elif policy == "second-server":
            points.append((part, "on-site", MOVE))
        elif policy == "spare-on-shelf" and part == "power supply":
            points.append((part, "on-site", WORK[part]))
        else:
            points.append((part, "nbd", WORK[part]))
    for _ in range(lone_drives):
        if policy == "four-hour":
            points.append(("drive", "four-hour", DRIVE_SWAP + RESTORE))
        elif policy == "second-server":
            points.append(("drive", "on-site", MOVE))
        else:
            points.append(("drive", "nbd", DRIVE_SWAP + RESTORE))
    return points


def build_table(waits: dict[str, list[Fraction]]) -> dict[str, dict[str, float]]:
    mean = {k: float(sum(v, Fraction(0)) / len(v)) for k, v in waits.items()}
    table = {}
    for build, (_, _, mirrored) in BUILDS.items():
        events = expected = long_rate = 0.0
        for part, wait, after in single_points(build):
            lam = rate(part)
            events += lam
            expected += lam * (mean[wait] + after)
            long_rate += lam * float(share_over(waits[wait], Fraction(LONG_HOURS) - Fraction(after)))
        table[build] = {
            "events_per_year": events,
            "expected_unplanned_h": expected,
            "expected_planned_h": (2 * rate("drive") * DRIVE_SWAP) if mirrored else 0.0,
            "p_long_1y": 1 - math.exp(-long_rate),
            "p_long_5y": 1 - math.exp(-5 * long_rate),
            "p_two_or_more_1y": 1 - math.exp(-events) * (1 + events),
        }
    return table


# --- whole histories (labelled Monte Carlo) ----------------------------------

HISTORY_SEED = 3685
HISTORY_DRAWS = 400_000


def _poisson(rng: random.Random, mean: float) -> int:
    """Knuth's method; the means here are a few hundredths."""
    limit, k, p = math.exp(-mean), 0, rng.random()
    while p > limit:
        k += 1
        p *= rng.random()
    return k


def sample_histories(
    build: str, waits: dict[str, list[Fraction]], years: int = 5,
    draws: int = HISTORY_DRAWS, seed: int = HISTORY_SEED,
) -> dict[str, float]:
    """Seeded Monte Carlo: draw every fault of ``years`` years, give each a
    random minute of the week, and look for an outage over 24 hours."""
    rng = random.Random(seed)
    points = [(rate(part) * years, [float(w) for w in waits[wait]], after)
              for part, wait, after in single_points(build)]
    long_histories = several = 0
    for _ in range(draws):
        faults, long_one = 0, False
        for mean, wait_hours, after in points:
            for _ in range(_poisson(rng, mean)):
                faults += 1
                if wait_hours[rng.randrange(MINUTES_PER_WEEK)] + after > LONG_HOURS:
                    long_one = True
        long_histories += long_one
        several += faults >= 2
    p = long_histories / draws
    return {
        "p_long": p,
        "standard_error": math.sqrt(p * (1 - p) / draws),
        "p_two_or_more_faults": several / draws,
        "draws": draws,
        "years": years,
    }


# --- the mirror ---------------------------------------------------------------


def mirror(waits: dict[str, list[Fraction]]) -> dict:
    nbd = waits["nbd"]
    lam = rate("drive")
    mean_window = float(sum(nbd, Fraction(0)) / len(nbd)) + DRIVE_SWAP + REBUILD
    # The backend uses the mean window. This is the expectation over every
    # minute of the week instead; the two differ in the ninth decimal place.
    full = sum(
        1 - math.exp(-lam * (float(w) + DRIVE_SWAP + REBUILD) / HOURS_PER_YEAR) for w in nbd
    ) / len(nbd)
    unreadable = {}
    for tb in (2, 4, 8):
        for label, bits_per_error in (("1e14", 10**14), ("1e15", 10**15)):
            bits = tb * 10**12 * 8
            unreadable[f"{tb}TB/{label}"] = -math.expm1(-bits / bits_per_error)
    return {
        "window_hours": mean_window,
        "second_failure_mean_window": 1 - math.exp(-lam * mean_window / HOURS_PER_YEAR),
        "second_failure_over_the_week": full,
        "second_failure_per_year": 2 * lam * full,
        "unreadable": unreadable,
    }


def tables(with_samples: bool = True) -> dict:
    waits = enumerate_waits()
    out = {
        "waits": {k: {s: float(v) for s, v in stats(w).items()} for k, w in waits.items()},
        "waits_exact": {k: {s: str(v) for s, v in stats(w).items()} for k, w in waits.items()},
        "supply_factor": supply_factor(),
        "builds": build_table(waits),
        "mirror": mirror(waits),
    }
    if with_samples:
        out["monte_carlo_waits"] = {"seed": WAIT_SEED, "draws": WAIT_DRAWS, **sample_waits()}
        out["monte_carlo_histories"] = {
            "seed": HISTORY_SEED,
            **{b: sample_histories(b, waits) for b in ("as-traced", "one-drive", "four-hour")},
        }
    return out


def main(argv: list[str]) -> int:
    t = tables()
    if "--json" in argv:
        print(json.dumps(t, indent=1))
        return 0
    print("Wait over the week, by enumeration of 10,080 minute midpoints (hours)")
    for kind, s in t["waits"].items():
        print(f"  {kind:10s} mean {s['mean']:.4f} ({t['waits_exact'][kind]['mean']})  median {s['median']:.2f}"
              f"  min {s['min']:.3f}  max {s['max']:.3f}  >23 h {100 * s['over_23']:.2f}%"
              f"  >24 h {100 * s['over_24']:.2f}%  >48 h {100 * s['over_48']:.2f}%")
    mc = t["monte_carlo_waits"]
    print(f"Seeded Monte Carlo over fault times (seed {mc['seed']}, {mc['draws']:,} draws; a sample)")
    for kind in ("nbd", "on-site"):
        s = mc[kind]
        print(f"  {kind:10s} mean {s['mean']:.4f}  median {s['median']:.2f}  min {s['min']:.3f}"
              f"  max {s['max']:.3f}  >23 h {100 * s['over_23']:.2f}%  >48 h {100 * s['over_48']:.2f}%")
    print(f"Supply rate factor for the closet's hot hours: x{t['supply_factor']:.4f}")
    print("Builds (all rates estimated)")
    print("  build            faults/yr  E[unplanned h/yr]  planned  P(>24 h) 1 yr   5 yr   P(2+ faults) 1 yr")
    for b, r in t["builds"].items():
        print(f"  {b:16s} {r['events_per_year']:.5f}  {r['expected_unplanned_h']:.3f}"
              f"              {r['expected_planned_h']:.3f}    {100 * r['p_long_1y']:.3f}%"
              f"       {100 * r['p_long_5y']:.3f}%  {100 * r['p_two_or_more_1y']:.4f}%")
    print("Seeded Monte Carlo over five-year histories (a sample)")
    for b, r in t["monte_carlo_histories"].items():
        if b == "seed":
            continue
        print(f"  {b:16s} P(an outage over 24 h) {100 * r['p_long']:.3f}% ± {100 * r['standard_error']:.3f}"
              f"   two or more faults {100 * r['p_two_or_more_faults']:.3f}%   ({r['draws']:,} histories)")
    m = t["mirror"]
    print(f"Mirror: window {m['window_hours']:.2f} h; second failure {1e6 * m['second_failure_mean_window']:.2f}"
          f" per million by the mean window, {1e6 * m['second_failure_over_the_week']:.2f} over the week;"
          f" {1e6 * m['second_failure_per_year']:.3f} per million a year")
    for k, v in m["unreadable"].items():
        print(f"  unreadable sector in a rebuild, {k}: {100 * v:.2f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
