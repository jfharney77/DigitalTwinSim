#!/usr/bin/env python3
"""Every table in NvidiaGeForceNOW/spec_ratecontrol.md, computed a second way.

DCI-308. This file shares no code with ``NvidiaGeForceNOW/backend``: it
imports nothing from the twin, restates the twin's constants by hand, compares
queue waits by exact cross-multiplication (``Fraction`` in the closed
forms), and writes the frame loop as a
generator over (capacity, jitter) pairs. ``NvidiaGeForceNOW/backend/tests/
test_ratecontrol_tool.py`` loads it by path and holds the backend's
``app/ratecontrol.py`` to it number for number.

    python3 tools/geforce_now_rate_tables.py           # print the tables
    python3 tools/geforce_now_rate_tables.py --json    # the same, as JSON

The model, stated once (the spec file has the derivations):

* frame ``n`` carries ``rate // FPS`` bits into a first-in-first-out queue
  that drains ``capacity // FPS`` bits a frame interval;
* its queue wait is ``backlog / capacity``; it is late when that is more
  than the 16 ms slack;
* the receiver reports the wait in whole microseconds (plus a jitter draw)
  and the bits it was delivered in that interval, and the sender sees both
  ``lag`` frames later, after it has sent frame ``n + lag``;
* a report over the threshold sets the rate to ``backoff`` times the
  delivery rate it carries (never upward);
* otherwise, a dwell after the last change, the rate may step up.

Feedback lag, jitter, threshold, back-off, dwell and the quiet level are
estimates or choices; the capacities, bitrates and the slack are the twin's
own illustrative constants. None is an NVIDIA figure.
"""

from __future__ import annotations

import argparse
import json
import math
from fractions import Fraction

# ---- The twin's constants, restated (not imported) ----------------------------

FRAMES_PER_SECOND = 120
SLACK = Fraction(16, 1000)  # seconds
RATE_4K = 42_000_000
RATE_ADAPTED = 18_000_000
RATE_FLOOR = 12_000_000
PATH_GOOD = 100_000_000
PATH_BAD = 24_000_000
TWIN_REACTION_FRAMES = 12
TWIN_LATE_BEFORE_REACTING = 9
TWIN_LATE_IN_ALL = 38

MICRO = 1_000_000
QUANTUM = 100_000  # rates move in steps of 0.1 Mbit/s

# ---- Defaults for the controller (estimates and choices) ----------------------

THETA_US = 8_000
BACKOFF_PCT = 75
LAG_US = 20_000
DWELL_US = 100_000
QUIET_US = 1_000
MARGIN_PCT = 70
SIGMA_US = 2_000
JITTER_SEED = 308
PATH_SEED = 2026


def lag_in_frames(lag_us: int) -> int:
    return int(Fraction(lag_us * FRAMES_PER_SECOND, MICRO) + Fraction(1, 2))


def dwell_in_frames(dwell_us: int, lag: int) -> int:
    asked = int(Fraction(dwell_us * FRAMES_PER_SECOND, MICRO) + Fraction(1, 2))
    return max(asked, math.ceil(Fraction(5, 2) * lag), lag + 2)


def bound_ppm(theta_us: int, lag: int) -> int:
    """The largest overshoot of the capacity a step may make with no late
    frame, in parts per million: (S - theta) / ((lag + 2) frame intervals)."""
    spare_us = int(SLACK * MICRO) - theta_us
    return max(0, spare_us * FRAMES_PER_SECOND // (lag + 2))


# ---- Seeded draws ---------------------------------------------------------------


class Lcg:
    def __init__(self, seed: int):
        self.x = seed

    def uniform(self) -> float:
        self.x = (1_103_515_245 * self.x + 12_345) % 2**31
        return (self.x + 0.5) / 2**31


def gaussian_jitter(frames: int, sigma_us: int, seed: int = JITTER_SEED) -> list[int]:
    g = Lcg(seed)
    out = []
    for _ in range(frames):
        u1, u2 = g.uniform(), g.uniform()
        out.append(round(sigma_us * math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)))
    return out


def markov_path(frames: int, mean_good_s: float, mean_bad_s: float, seed: int = PATH_SEED) -> list[int]:
    g = Lcg(seed)
    caps: list[int] = []
    good = True
    while len(caps) < frames:
        mean = (mean_good_s if good else mean_bad_s) * FRAMES_PER_SECOND
        stay = max(1, math.ceil(-mean * math.log(1 - g.uniform())))
        caps.extend([PATH_GOOD if good else PATH_BAD] * stay)
        good = not good
    return caps[:frames]


# ---- The frame loop -----------------------------------------------------------------


def stream(path, start, theta_us, backoff_pct, lag, dwell, climb, pct, quiet,
           quiet_us=QUIET_US, top=RATE_4K, bottom=RATE_FLOOR):
    """Yield one record per frame. ``path`` is an iterable of
    ``(capacity_bps, jitter_us)``; ``climb`` is ``"none"``, ``"bound"``,
    ``"ratio"`` or ``"jump"``."""
    queued = 0  # bits ahead of the next frame
    rate = start
    changed_at = -1
    reports: list[tuple[int, int]] = []  # (wait reported in us, delivery rate)
    for n, (cap, noise) in enumerate(path):
        wait_us = queued * MICRO // cap
        size = rate // FRAMES_PER_SECOND
        room = cap // FRAMES_PER_SECOND
        delivered = min(queued + size, room) * FRAMES_PER_SECOND
        reports.append((wait_us + noise, delivered))
        record = {"n": n, "capacity": cap, "rate": rate, "waitUs": wait_us,
                  "late": queued * SLACK.denominator > SLACK.numerator * cap, "event": ""}
        queued = max(0, queued + size - room)

        seen = n - lag
        if seen >= 0:
            seen_wait, seen_rate = reports[seen]
            if seen_wait > theta_us:
                down = max(bottom, (seen_rate * backoff_pct // 100) // QUANTUM * QUANTUM)
                if down < rate:
                    rate, changed_at, record["event"] = down, n, "backoff"
            elif climb != "none" and rate < top and n - changed_at >= dwell:
                span = dwell - lag
                calm = sum(w for w, _ in reports[seen - span + 1: seen + 1]) <= quiet_us * span
                if calm or not quiet:
                    if climb == "jump":
                        up = top
                    elif climb == "ratio":
                        up = rate + rate * pct // 100
                    else:
                        up = rate + rate * (pct * bound_ppm(theta_us, lag) // 100) // MICRO
                    up = min(top, up // QUANTUM * QUANTUM)
                    if up > rate:
                        rate, changed_at, record["event"] = up, n, "step"
        yield record


def summary(records) -> dict:
    records = list(records)
    return {
        "late": sum(r["late"] for r in records),
        "meanRateBps": sum(r["rate"] for r in records) // len(records),
        "peakWaitUs": max(r["waitUs"] for r in records),
        "backoffs": sum(r["event"] == "backoff" for r in records),
        "steps": sum(r["event"] == "step" for r in records),
        "rates": [r["rate"] for r in records],
        "lateFrames": [r["n"] for r in records if r["late"]],
    }


def quiet_path(cap: int, frames: int):
    return ((cap, 0) for _ in range(frames))


# ---- Closed forms ---------------------------------------------------------------------


def onset_closed_form(rate: int, cap: int, theta_us: int, lag: int, backoff_pct: int,
                      bottom: int = RATE_FLOOR) -> dict:
    """Late frames when ``rate`` meets a path of ``cap`` with an empty queue:
    frames on the way up plus frames on the way down, with no simulation."""
    grow = rate // FRAMES_PER_SECOND - cap // FRAMES_PER_SECOND
    n_theta = next(n for n in range(10**6) if n * grow * MICRO // cap > theta_us)
    last_old = n_theta + lag
    up = sum(1 for n in range(last_old + 1) if Fraction(n * grow, cap) > SLACK)
    peak = Fraction((last_old + 1) * grow, cap)
    new_rate = max(bottom, (cap // FRAMES_PER_SECOND * FRAMES_PER_SECOND * backoff_pct // 100)
                   // QUANTUM * QUANTUM)
    drain = Fraction(cap // FRAMES_PER_SECOND - new_rate // FRAMES_PER_SECOND, cap)
    down = max(0, math.ceil((peak - SLACK) / drain)) if peak > SLACK else 0
    return {"firstOver": n_theta, "lastOld": last_old, "up": up, "down": down,
            "late": up + down, "peakUs": int(peak * MICRO), "newRateBps": new_rate}


def twin_today() -> dict:
    """The twin's scripted reaction: 12 frames at 42 Mbit/s, then 18."""
    rates = [RATE_4K] * TWIN_REACTION_FRAMES + [RATE_ADAPTED] * 228
    queued, late_first, late_all = 0, 0, 0
    for i, rate in enumerate(rates):
        if Fraction(queued, PATH_BAD) > SLACK:
            late_all += 1
            late_first += i < TWIN_REACTION_FRAMES
        queued = max(0, queued + rate // FRAMES_PER_SECOND - PATH_BAD // FRAMES_PER_SECOND)
    return {"lateBeforeReacting": late_first, "late": late_all, "backlogLeft": queued}


def false_alarms_gaussian(theta_us: int, sigma_us: int = SIGMA_US) -> float:
    """Per second, on an idle queue, one report a frame."""
    return FRAMES_PER_SECOND * 0.5 * math.erfc(theta_us / sigma_us / math.sqrt(2))


def false_alarms_exponential(theta_us: int, mean_us: int = SIGMA_US, in_a_row: int = 1) -> float:
    return FRAMES_PER_SECOND * math.exp(-theta_us / mean_us) ** in_a_row


def safe_margin(theta_us: int, lag: int, dwell: int, quiet_us: int = QUIET_US) -> float:
    """The largest margin m for which a step of m times the bound cannot make
    a late frame, allowing for the overshoot the quiet test cannot see."""
    interval_us = MICRO / FRAMES_PER_SECOND
    bound = bound_ppm(theta_us, lag) / MICRO
    if bound == 0:
        return 0.0
    span = dwell - lag
    unseen = 2 * quiet_us / ((span - 1) * interval_us)
    return ((1 + bound) / (1 + unseen) - 1) / bound


def probe_optimum(bad_spell_s: float, late_per_probe: int, weight: float) -> dict:
    period = math.sqrt(2 * bad_spell_s * late_per_probe / weight)
    return {"periodS": period,
            "costPerSpell": bad_spell_s / period * late_per_probe + weight * period / 2}


# ---- The tables --------------------------------------------------------------------------


def onset_table() -> list[dict]:
    rows = []
    for theta, pct, lag_us in ((8_000, 75, 20_000), (8_000, 90, 20_000), (8_000, 60, 20_000),
                               (16_000, 75, 20_000)):
        lag = lag_in_frames(lag_us)
        closed = onset_closed_form(RATE_4K, PATH_BAD, theta, lag, pct)
        run = summary(stream(quiet_path(PATH_BAD, 600), RATE_4K, theta, pct, lag,
                             dwell_in_frames(DWELL_US, lag), "none", 0, True))
        rows.append({"thetaUs": theta, "backoffPct": pct, "lagUs": lag_us,
                     "late": run["late"], "closedForm": closed["late"],
                     "peakUs": run["peakWaitUs"]})
    return rows


def onset_grid() -> list[dict]:
    rows = []
    for theta in (4_000, 8_000, 16_000):
        for lag in range(1, 6):
            for pct in (60, 75, 90):
                closed = onset_closed_form(RATE_4K, PATH_BAD, theta, lag, pct)
                run = summary(stream(quiet_path(PATH_BAD, 900), RATE_4K, theta, pct, lag,
                                     dwell_in_frames(DWELL_US, lag), "none", 0, True))
                rows.append({"thetaUs": theta, "lag": lag, "backoffPct": pct,
                             "late": run["late"], "closedForm": closed["late"]})
    return rows


CLIMB_POLICIES = (
    ("hold", "none", 0, True, DWELL_US),
    ("bound", "bound", MARGIN_PCT, True, DWELL_US),
    ("ratio-1.4", "ratio", 40, False, DWELL_US),
    ("ratio-1.3", "ratio", 30, False, DWELL_US),
    ("jump-50ms", "jump", 0, False, 50_000),
    ("jump-250ms", "jump", 0, False, 250_000),
)


def climb_table(seconds: int = 10) -> list[dict]:
    rows = []
    frames = seconds * FRAMES_PER_SECOND
    for name, climb, pct, quiet, dwell_us in CLIMB_POLICIES:
        for lag_us in (20_000, 30_000, 40_000):
            lag = lag_in_frames(lag_us)
            dwell = dwell_in_frames(dwell_us, lag) if climb == "bound" else max(
                lag + 2, lag_in_frames(dwell_us))
            run = summary(stream(quiet_path(PATH_BAD, frames), RATE_ADAPTED, THETA_US,
                                 BACKOFF_PCT, lag, dwell, climb, pct, quiet))
            rows.append({"policy": name, "lagUs": lag_us, "late": run["late"],
                         "meanRateBps": run["meanRateBps"], "peakUs": run["peakWaitUs"]})
    return rows


def recovery_table() -> list[dict]:
    rows = []
    for name, climb, pct, quiet, dwell_us in CLIMB_POLICIES:
        lag = lag_in_frames(LAG_US)
        dwell = dwell_in_frames(dwell_us, lag) if climb == "bound" else max(
            lag + 2, lag_in_frames(dwell_us))
        run = summary(stream(quiet_path(PATH_GOOD, FRAMES_PER_SECOND), RATE_ADAPTED, THETA_US,
                             BACKOFF_PCT, lag, dwell, climb, pct, quiet))
        reach = next((i for i, r in enumerate(run["rates"]) if r == RATE_4K), None)
        rows.append({"policy": name, "meanRateBps": run["meanRateBps"], "late": run["late"],
                     "framesToTop": reach})
    return rows


START_RATES = (12_000_000, 18_000_000, 24_000_000, 30_000_000, 36_000_000, 42_000_000)


def bound_sweep(margin_pct: int, seconds: int = 4, lags_us=(10_000, 20_000, 30_000, 40_000),
                step_mbps: int = 1, theta_us: int = THETA_US, spec_rule: bool = False) -> dict:
    """Late frames of the bounded climb over every start rate, lag and
    capacity (18 to 100 Mbit/s), jitter off. ``spec_rule`` swaps in the
    catalog spec's bound, (S - theta) / D with no allowance for frames."""
    worst, total, cases = 0, 0, 0
    worst_case = None
    for lag_us in lags_us:
        lag = lag_in_frames(lag_us)
        dwell = dwell_in_frames(DWELL_US, lag)
        for cap in range(18_000_000, 100_000_001, step_mbps * 1_000_000):
            for start in START_RATES:
                if start > cap:
                    continue
                if spec_rule:
                    ppm = (int(SLACK * MICRO) - theta_us) * MICRO // lag_us
                    pct = margin_pct * ppm // MICRO  # as a ratio step, in per cent
                    run = summary(stream(quiet_path(cap, seconds * FRAMES_PER_SECOND), start,
                                         theta_us, BACKOFF_PCT, lag, dwell, "ratio", pct, True))
                else:
                    run = summary(stream(quiet_path(cap, seconds * FRAMES_PER_SECOND), start,
                                         theta_us, BACKOFF_PCT, lag, dwell, "bound",
                                         margin_pct, True))
                cases += 1
                total += run["late"]
                if run["late"] > worst:
                    worst, worst_case = run["late"], {"lagUs": lag_us, "capacityBps": cap,
                                                      "startBps": start}
    return {"marginPct": margin_pct, "cases": cases, "late": total, "worst": worst,
            "worstCase": worst_case}


def margin_table() -> list[dict]:
    rows = []
    for lag_us in (10_000, 20_000, 30_000, 40_000):
        lag = lag_in_frames(lag_us)
        dwell = dwell_in_frames(DWELL_US, lag)
        largest = 0
        for pct in range(60, 101):
            if bound_sweep(pct, seconds=3, lags_us=(lag_us,), step_mbps=2)["late"] == 0:
                largest = pct
            else:
                break
        rows.append({"lagUs": lag_us, "lag": lag, "dwell": dwell,
                     "boundPpm": bound_ppm(THETA_US, lag),
                     "specBoundPpm": (int(SLACK * MICRO) - THETA_US) * MICRO // lag_us,
                     "safeMargin": safe_margin(THETA_US, lag, dwell),
                     "largestCleanPct": largest})
    return rows


FRONTIER_GRID = [(theta, pct, margin, dwell_us)
                 for theta in (6_000, 8_000, 10_000, 12_000)
                 for pct in (60, 75, 90)
                 for margin in (35, 70)
                 for dwell_us in (100_000, 200_000)]


def frontier(seconds: int = 120, mean_good_s: float = 20.0, mean_bad_s: float = 5.0) -> list[dict]:
    frames = seconds * FRAMES_PER_SECOND
    caps = markov_path(frames, mean_good_s, mean_bad_s)
    noise = gaussian_jitter(frames, SIGMA_US)
    lag = lag_in_frames(LAG_US)
    points = []
    for theta, pct, margin, dwell_us in FRONTIER_GRID:
        run = summary(stream(zip(caps, noise), RATE_4K, theta, pct, lag,
                             dwell_in_frames(dwell_us, lag), "bound", margin, True))
        points.append({"thetaUs": theta, "backoffPct": pct, "marginPct": margin,
                       "dwellUs": dwell_us, "latePerMinute": run["late"] * 60 / seconds,
                       "meanRateBps": run["meanRateBps"], "backoffs": run["backoffs"]})
    for p in points:
        p["pareto"] = not any(
            (q["latePerMinute"] <= p["latePerMinute"] and q["meanRateBps"] >= p["meanRateBps"])
            and (q["latePerMinute"] < p["latePerMinute"] or q["meanRateBps"] > p["meanRateBps"])
            for q in points)
    return points


def everything() -> dict:
    return {
        "twinToday": twin_today(),
        "twinAsLag": summary(stream(quiet_path(PATH_BAD, 600), RATE_4K, THETA_US, BACKOFF_PCT,
                                    9, 23, "none", 0, True))["late"],
        "onset": onset_table(),
        "onsetGrid": onset_grid(),
        "falseAlarms": [{"thetaUs": t, "gaussianPerSecond": false_alarms_gaussian(t),
                         "exponentialPerSecond": false_alarms_exponential(t),
                         "exponentialThreeInARowPerSecond": false_alarms_exponential(t, in_a_row=3)}
                        for t in (4_000, 6_000, 8_000, 10_000)],
        "climb": climb_table(),
        "recovery": recovery_table(),
        "margins": margin_table(),
        "boundSweep": bound_sweep(MARGIN_PCT),
        "specRuleSweep": bound_sweep(100, spec_rule=True),
        "frontier": frontier(),
        "probe": probe_optimum(5.0, 10, 20.0),
    }


def _mb(bps: int) -> str:
    return f"{bps / 1e6:.1f}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = everything()
    if args.json:
        print(json.dumps(data, indent=1))
        return
    t = data["twinToday"]
    print(f"Twin today: {t['lateBeforeReacting']} late in the first {TWIN_REACTION_FRAMES}, "
          f"{t['late']} in all; the same controller with a 9-frame lag: {data['twinAsLag']}")
    print("\nOnset (42 Mbit/s onto 24 Mbit/s)")
    for r in data["onset"]:
        print(f"  theta {r['thetaUs'] / 1000:g} ms, back off to {r['backoffPct']}%: "
              f"{r['late']} late (closed form {r['closedForm']}), peak {r['peakUs'] / 1000:.2f} ms")
    bad = [r for r in data["onsetGrid"] if r["late"] != r["closedForm"]]
    print(f"  closed form against the frame loop over {len(data['onsetGrid'])} cases: "
          f"{len(bad)} differ")
    print("\nFalse alarms a second on an idle queue (jitter 2 ms, estimate)")
    for r in data["falseAlarms"]:
        print(f"  theta {r['thetaUs'] / 1000:g} ms: Gaussian {r['gaussianPerSecond']:.3g}, "
              f"exponential {r['exponentialPerSecond']:.3g}, "
              f"exponential three in a row {r['exponentialThreeInARowPerSecond']:.3g}")
    print("\nClimb on a path that stays at 24 Mbit/s for 10 s, from 18 Mbit/s")
    for r in data["climb"]:
        print(f"  {r['policy']:<11} lag {r['lagUs'] // 1000} ms: {r['late']:>4} late, "
              f"mean {_mb(r['meanRateBps'])} Mbit/s, peak wait {r['peakUs'] / 1000:.2f} ms")
    print("\nFirst second on a recovered path (100 Mbit/s), lag 20 ms")
    for r in data["recovery"]:
        print(f"  {r['policy']:<11} mean {_mb(r['meanRateBps'])} Mbit/s, {r['late']} late, "
              f"at 42 Mbit/s after {r['framesToTop']} frames")
    print("\nThe step bound and its margin (theta 8 ms)")
    for r in data["margins"]:
        print(f"  lag {r['lagUs'] // 1000} ms ({r['lag']} frames), dwell {r['dwell']} frames: "
              f"bound {r['boundPpm'] / 1e4:.1f}% (spec's {r['specBoundPpm'] / 1e4:.1f}%), "
              f"safe margin {r['safeMargin']:.3f}, largest clean margin in the sweep "
              f"{r['largestCleanPct']}%")
    s, z = data["boundSweep"], data["specRuleSweep"]
    print(f"  margin {s['marginPct']}%: {s['late']} late over {s['cases']} cases")
    print(f"  the spec's bound with margin 1: {z['late']} late over {z['cases']} cases, "
          f"worst {z['worst']} at {z['worstCase']}")
    print("\nFrontier on the seeded two-state path (120 s, jitter on); * is the Pareto set")
    for p in sorted(data["frontier"], key=lambda p: (p["latePerMinute"], -p["meanRateBps"])):
        print(f"  {'*' if p['pareto'] else ' '} theta {p['thetaUs'] / 1000:g} ms, "
              f"{p['backoffPct']}%, margin {p['marginPct']}%, dwell {p['dwellUs'] // 1000} ms: "
              f"{p['latePerMinute']:.0f} late/min, {_mb(p['meanRateBps'])} Mbit/s, "
              f"{p['backoffs']} back-offs")
    pr = data["probe"]
    print(f"\nProbe period that minimises cost (5 s bad spell, 10 late a probe, weight 20): "
          f"{pr['periodS']:.2f} s, {pr['costPerSpell']:.1f} late-frame equivalents a spell")


if __name__ == "__main__":
    main()
