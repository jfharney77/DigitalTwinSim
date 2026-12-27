#!/usr/bin/env python3
"""Recompute the slow-attack tables of DellPowerScaleCybersecurity (DCI-228).

Exact one-window probabilities plus the seeded sliding-window simulation
(seed 228). Prints the tables of ``spec_slow_attack.md`` and the figures to
pin in ``backend/app/slow.py``; ``--check`` exits non-zero if the pins differ.
Takes about a minute. Standard library only.
"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "DellPowerScaleCybersecurity" / "backend"))

from app import slow, slow_sim  # noqa: E402


def main(argv: list[str]) -> int:
    p = slow.DEFAULT_PROFILE
    stale = []
    print("window  one-window  calibrated  day/window  night/window  false days in 4,000 (uncalibrated)")
    for w in slow.WINDOWS:
        figures = slow_sim.calibrated_figures(p, w)
        one = slow.threshold(p, w)
        fired = slow_sim.false_lockout_days(slow_sim.day_maxima(p, w), one) * 4000 / slow.CALIBRATION_DAYS
        print(f"{w:>6}  {one:>10}  {figures.threshold:>10}  {figures.day_allowance:>10}  "
              f"{figures.night_allowance:>12}  {fired:>8.1f}")
        if figures != slow.PINNED[w]:
            stale.append(f"window {w}: {figures}")
    night = slow_sim.calibrated_night(p)
    print(f"night threshold: one-window {slow.threshold(p, slow.HOUR, period='night')}, "
          f"calibrated {night.threshold}, attacker {night.night_allowance} an hour")
    if night != slow.PINNED_NIGHT:
        stale.append(f"night: {night}")
    print("daily total (threshold, attacker's extra):", slow.daily_total(p))
    print("trace signal:", slow.trace_implied(p, 8, 40))
    for d in slow.DETECTORS:
        night_files, day_files = slow.files_per_day(p, d)
        print(f"{d:<12} night {night_files:>6}  day {day_files:>6}  "
              f"days to reach {slow.days_to_reach(slow.REACH_FILES, night_files, day_files)}")
    if stale:
        print("pins differ:", *stale, sep="\n  ")
    return 1 if stale and "--check" in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
