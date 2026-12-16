#!/usr/bin/env python3
"""Check DellCloudIQ's false-alarm numbers by simulation (TI-049).

Imports nothing from the app: it draws AR(1) Gaussian samples from the
standard library's seeded generator, applies the rule, and counts. Rare
settings cannot be simulated (three sigma, three in a row, independent samples
is about one flag in 50 million), so the checks use settings that fire often
and the independent-sample closed forms are printed beside them.

    python3 tools/cloudiq_alarm_check.py
"""

from __future__ import annotations

import math
import random

SEED = 4949


def tail(k: float) -> float:
    """P(|Z| > k)."""
    return math.erfc(k / math.sqrt(2.0))


def simulate_rates(k, persist, rho, samples, seed=SEED, swing=0.0):
    """(flagged samples, alarms opened) per sample on one healthy stream."""
    rng = random.Random(seed)
    s = math.sqrt(1.0 - rho * rho)
    noise = rng.gauss(0.0, 1.0)
    run = flagged = opened = 0
    for i in range(samples):
        noise = rho * noise + s * rng.gauss(0.0, 1.0)
        value = noise + swing * math.cos(2.0 * math.pi * (i % 288) / 288)
        run = run + 1 if abs(value) > k else 0
        if run >= persist:
            flagged += 1
            opened += run == persist
    return flagged / samples, opened / samples


def simulate_delay(shift, k, persist, rho, trials, seed=SEED):
    """Mean samples to the first alarm after a level change that stays."""
    rng = random.Random(seed)
    s = math.sqrt(1.0 - rho * rho)
    total = 0
    for _ in range(trials):
        noise = rng.gauss(0.0, 1.0)
        run = t = 0
        while run < persist:
            t += 1
            run = run + 1 if abs(shift + noise) > k else 0
            noise = rho * noise + s * rng.gauss(0.0, 1.0)
        total += t
    return total / trials


def main() -> None:
    fleet = 500 * 10 * 288
    print(f"samples a day: {fleet:,}")
    for persist in (1, 3):
        print(f"3 sigma, {persist} in a row, independent: {fleet * tail(3.0) ** persist:.6g} flags a day")
    for k, persist, rho in ((2.0, 2, 0.0), (2.0, 3, 0.8), (2.5, 2, 0.4)):
        flagged, opened = simulate_rates(k, persist, rho, 2_000_000)
        print(f"k={k} p={persist} rho={rho}: flagged {flagged:.5g}, opened {opened:.5g} a sample")
    for shift, persist, rho in ((2.0, 3, 0.0), (2.0, 3, 0.8), (5.0, 3, 0.0)):
        mean = simulate_delay(shift, 3.0, persist, rho, 5_000)
        print(f"shift {shift}, p={persist}, rho={rho}: {(mean - 1) * 5:.4g} minutes to the alarm")


if __name__ == "__main__":
    main()
