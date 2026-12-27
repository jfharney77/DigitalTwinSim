"""The sliding-window correction to ``slow.py``, by seeded simulation (DCI-228).

Not part of what a request runs: ``slow.py`` holds the figures this module
produced, and ``tests/test_slow.py`` and ``tools/psc_slow_tables.py`` rerun
it. Every draw comes from ``random.Random(seed)``, so a rerun is exact.
"""

from __future__ import annotations

import math
import random
from functools import lru_cache

from .slow import (
    CALIBRATION_DAYS,
    DEFAULT_BUDGET,
    HOUR,
    SEED,
    ActivityProfile,
    Budget,
    Figures,
    allowance_sliding,
    level_exceeded_on,
    span,
    threshold,
)


# --- the sliding window, by seeded simulation --------------------------------


def _arrivals(rng: random.Random, per_s: float, span: float) -> list[float]:
    out: list[float] = []
    if per_s <= 0:
        return out
    t = 0.0
    log = math.log
    uniform = rng.random
    while True:
        t -= log(1.0 - uniform()) / per_s
        if t >= span:
            return out
        out.append(t)


def _max_in_window(events: list[tuple[float, int]], window_s: float) -> int:
    best = running = start = 0
    for t, size in events:
        running += size
        while events[start][0] <= t - window_s:
            running -= events[start][1]
            start += 1
        if running > best:
            best = running
    return best


@lru_cache(maxsize=32)
def day_maxima(
    profile: ActivityProfile,
    window_s: float,
    days: int = CALIBRATION_DAYS,
    seed: int = SEED,
    period: str = "day",
) -> tuple[int, ...]:
    """The fullest sliding window of each simulated day, largest first."""
    rng = random.Random(seed)
    length = span(profile, period)
    night = period == "night"
    singles = (profile.singles_per_h_night if night else profile.singles_per_h_day) / 3600.0
    bursts = 0.0 if night else profile.bursts_per_h_day / 3600.0
    log_q = math.log(1.0 - 1.0 / profile.burst_mean) if profile.burst_mean > 1 else None
    out = []
    for _ in range(days):
        events = [(t, 1) for t in _arrivals(rng, singles, length)]
        for t in _arrivals(rng, bursts, length):
            size = 1 if log_q is None else int(math.log(1.0 - rng.random()) / log_q) + 1
            events.append((t, size))
        events.sort()
        out.append(_max_in_window(events, window_s))
    out.sort(reverse=True)
    return tuple(out)


def calibrate(
    profile: ActivityProfile,
    window_s: float,
    budget: Budget = DEFAULT_BUDGET,
    seed: int = SEED,
    days: int = CALIBRATION_DAYS,
    period: str = "day",
) -> int:
    """The one-window threshold, raised until a sliding window meets the
    budget on the simulated days."""
    maxima = day_maxima(profile, window_s, days, seed, period)
    return max(
        threshold(profile, window_s, budget, period),
        level_exceeded_on(maxima, budget.per_day),
    )


def false_lockout_days(maxima: tuple[int, ...], count: int) -> int:
    """Simulated days on which some window held more than ``count``."""
    return sum(1 for m in maxima if m > count)


def calibrated_figures(
    profile: ActivityProfile,
    window_s: int,
    budget: Budget = DEFAULT_BUDGET,
    days: int = CALIBRATION_DAYS,
    seed: int = SEED,
) -> Figures:
    """One window's threshold and allowances, all by simulation."""
    theta = calibrate(profile, window_s, budget, seed, days)
    return Figures(
        theta,
        allowance_sliding(theta, day_maxima(profile, window_s, days, seed), budget),
        allowance_sliding(theta, day_maxima(profile, window_s, days, seed, "night"), budget),
    )


def calibrated_night(
    profile: ActivityProfile,
    budget: Budget = DEFAULT_BUDGET,
    days: int = CALIBRATION_DAYS,
    seed: int = SEED,
) -> Figures:
    """The threshold set from night behaviour and what it leaves at night."""
    theta = calibrate(profile, HOUR, budget, seed, days, "night")
    maxima = day_maxima(profile, HOUR, days, seed, "night")
    return Figures(theta, 0, allowance_sliding(theta, maxima, budget))
