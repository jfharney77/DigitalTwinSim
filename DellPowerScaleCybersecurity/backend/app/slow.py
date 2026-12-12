"""How slow an attack must go to stay under a count threshold (DCI-228).

Pure arithmetic, like ``engine.py``: no IO, no timers, no unseeded chance.
This is a **counts-only model of the threshold the twin states in words**,
not of Dell's or Superna's detector, whose logic is not published. Every
activity figure is an estimate the reader can edit.

The model
---------
One identity's owner, on a working day, makes single modifying writes as a
Poisson stream and copy bursts (unzipping an archive, saving a folder) as a
second Poisson stream, each burst a geometric number of files. The events in
a window of ``W`` seconds are then compound Poisson. At night the owner is
away and only a trickle of background writes remains. One modifying write is
one file and one event, and a burst lands inside a single window, which
overstates what a short window has to tolerate.

A rate detector locks the account when a window holds more than ``theta``
events. ``theta`` is the lowest count that keeps false lockouts inside the
budget. The exact one-window probability (:func:`window_pmf`) undercounts a
sliding window, so the default thresholds are calibrated by a seeded
simulation in ``slow_sim.py``: the largest count any sliding window holds on
each simulated day. The same list of daily maxima gives the attacker's
allowance, because a steady attacker adds the same number of events to every
window.

The calibrated figures are pinned here (``PINNED``), so this module draws no
random numbers and no request runs 20,000 simulated days;
``tests/test_slow.py`` reruns the calibration.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

#: Seed of every calibration simulation.
SEED = 228
#: Simulated working days behind each pinned threshold.
CALIBRATION_DAYS = 20_000
#: Windows the table covers, in seconds.
WINDOWS = (10, 60, 600, 3600)
#: The window the rate detector uses in the trace and the night detector uses.
HOUR = 3600
#: The estimated reach of one identity, in files.
REACH_FILES = 400_000


@dataclass(frozen=True)
class ActivityProfile:
    """One owner's modifying writes. The defaults are estimates."""

    singles_per_h_day: float = 120.0
    bursts_per_h_day: float = 1.0
    burst_mean: float = 200.0
    singles_per_h_night: float = 2.0
    day_hours: float = 8.0
    source: str = "estimate"

    @property
    def day_s(self) -> float:
        return self.day_hours * 3600.0

    @property
    def night_s(self) -> float:
        return 86_400.0 - self.day_s

    @property
    def mean_per_day(self) -> float:
        return self.day_hours * (
            self.singles_per_h_day + self.bursts_per_h_day * self.burst_mean
        )


@dataclass(frozen=True)
class Detector:
    """Lock when more than ``threshold`` events fall in ``window_s``."""

    kind: str  # "rate" | "rate_by_period" | "daily_total"
    window_s: int
    threshold: int
    period: str  # "day" | "night" | "all"


@dataclass(frozen=True)
class Budget:
    """What the defender and the attacker each accept."""

    false_lockouts_per_year: float = 1.0
    working_days: int = 250
    attacker_risk_per_day: float = 0.05

    @property
    def per_day(self) -> float:
        return self.false_lockouts_per_year / self.working_days


DEFAULT_PROFILE = ActivityProfile()
DEFAULT_BUDGET = Budget()


# --- exact one-window probabilities ------------------------------------------


def burst_pmf(mu: float, mean_size: float, n_max: int) -> list[float]:
    """Events from bursts in one window: Poisson(``mu``) bursts, each a
    geometric number of files on 1, 2, ... with the given mean.

    This compound law (Polya-Aeppli) has a three-term form of the Panjer
    recursion, so it costs one pass rather than a double sum.
    """
    p = 1.0 / mean_size
    q = 1.0 - p
    g = [0.0] * (n_max + 1)
    g[0] = math.exp(-mu)
    if n_max >= 1:
        g[1] = mu * p * g[0]
    for n in range(2, n_max + 1):
        g[n] = ((2 * (n - 1) * q + mu * p) * g[n - 1] - (n - 2) * q * q * g[n - 2]) / n
    return g


def _poisson(lam: float) -> tuple[int, list[float]]:
    """``(first n, pmf)`` over the range that holds all but a negligible part
    of a Poisson law, computed through logarithms so a mean of 960 does not
    underflow."""
    if lam <= 0:
        return 0, [1.0]
    spread = 12.0 * math.sqrt(lam) + 25.0
    lo = max(0, int(lam - spread))
    hi = int(lam + spread)
    return lo, [
        math.exp(n * math.log(lam) - lam - math.lgamma(n + 1)) for n in range(lo, hi + 1)
    ]


def _rates(profile: ActivityProfile, window_s: float, period: str) -> tuple[float, float]:
    """``(expected single writes, expected bursts)`` in one window."""
    if period == "night":
        return profile.singles_per_h_night * window_s / 3600.0, 0.0
    return (
        profile.singles_per_h_day * window_s / 3600.0,
        profile.bursts_per_h_day * window_s / 3600.0,
    )


@lru_cache(maxsize=64)
def _parts(
    profile: ActivityProfile, window_s: float, period: str
) -> tuple[int, list[float], list[float], list[float]]:
    """``(first singles count, singles pmf, bursts pmf, bursts tails)`` for
    one window; ``tails[n]`` is P(burst events >= n)."""
    lam, mu = _rates(profile, window_s, period)
    lo, singles = _poisson(lam)
    if mu <= 0:
        bursts = [1.0]
    else:
        m = profile.burst_mean
        n_max = int(mu * m + 12.0 * m * math.sqrt(2.0 * mu) + 40.0 * m)
        bursts = burst_pmf(mu, m, n_max)
    tails = [0.0] * (len(bursts) + 1)
    running = 0.0
    for n in range(len(bursts) - 1, -1, -1):
        running += bursts[n]
        tails[n] = running
    return lo, singles, bursts, tails


def window_pmf(
    profile: ActivityProfile, window_s: float, period: str = "day"
) -> list[float]:
    """Probability of 0, 1, 2, ... owner events in one window: the singles
    convolved with the bursts. The thresholds do not need the whole list
    (:func:`exceedance` sums only the tail), so this is the check on them."""
    lo, singles, bursts, _ = _parts(profile, window_s, period)
    out = [0.0] * (lo + len(singles) + len(bursts))
    for i, s in enumerate(singles):
        if s < 1e-18:
            continue
        for n, b in enumerate(bursts, start=lo + i):
            out[n] += s * b
    return out


def exceedance(profile: ActivityProfile, window_s: float, count: int, period: str = "day") -> float:
    """P(more than ``count`` owner events in one window)."""
    if count < 0:
        return 1.0
    lo, singles, _, tails = _parts(profile, window_s, period)
    top = len(tails) - 1
    total = 0.0
    for i, s in enumerate(singles):
        need = count + 1 - (lo + i)
        total += s * (tails[0] if need <= 0 else tails[need] if need <= top else 0.0)
    return total


def _lowest_count(profile: ActivityProfile, window_s: float, limit: float, period: str = "day") -> int:
    """The lowest ``c`` with P(N > c) <= ``limit``."""
    lo, singles, _, tails = _parts(profile, window_s, period)
    low, high = 0, lo + len(singles) + len(tails)
    while low < high:
        mid = (low + high) // 2
        if exceedance(profile, window_s, mid, period) <= limit:
            high = mid
        else:
            low = mid + 1
    return low


def span(profile: ActivityProfile, period: str) -> float:
    return profile.night_s if period == "night" else profile.day_s


def threshold(
    profile: ActivityProfile,
    window_s: float,
    budget: Budget = DEFAULT_BUDGET,
    period: str = "day",
) -> int:
    """The uncalibrated threshold: the day cut into windows that do not
    overlap, each given an equal share of the daily budget."""
    windows = span(profile, period) / window_s
    return _lowest_count(profile, window_s, budget.per_day / windows, period)


# --- the attacker ------------------------------------------------------------


def level_exceeded_on(maxima: tuple[int, ...], share: float) -> int:
    """The lowest count that at most ``share`` of the days go above."""
    return maxima[min(len(maxima) - 1, int(math.floor(share * len(maxima) + 1e-9)))]



def allowance(
    profile: ActivityProfile,
    theta: int,
    window_s: float,
    budget: Budget = DEFAULT_BUDGET,
    period: str = "day",
) -> int:
    """Uncalibrated: the most events per window the attacker can add to the
    owner's own with ``attacker_risk_per_day`` of being seen, at night as by
    day (the night's background writes count against the attacker too)."""
    windows = span(profile, period) / window_s
    level = _lowest_count(profile, window_s, budget.attacker_risk_per_day / windows, period)
    return max(0, theta - level)


def allowance_sliding(
    theta: int, maxima: tuple[int, ...], budget: Budget = DEFAULT_BUDGET
) -> int:
    """The same against a sliding window: ``theta`` less the level the
    owner's fullest window passes on ``attacker_risk_per_day`` of days."""
    return max(0, theta - level_exceeded_on(maxima, budget.attacker_risk_per_day))


def silent_night_files(profile: ActivityProfile, theta: int, window_s: float) -> int:
    """The bound with no background at all: evenly spaced events put at most
    ``ceil(rate * W)`` in any window, so the rate is ``theta / W``. A real
    night has a few writes of its own, so :func:`allowance` is what the
    tables use."""
    return int(theta * profile.night_s / window_s)


def daily_total(
    profile: ActivityProfile, budget: Budget = DEFAULT_BUDGET
) -> tuple[int, int]:
    """``(threshold, attacker's extra files a day)`` for a detector that
    counts one identity's whole working day. One window a day, so there is
    nothing to calibrate."""
    theta = _lowest_count(profile, profile.day_s, budget.per_day)
    level = _lowest_count(profile, profile.day_s, budget.attacker_risk_per_day)
    return theta, max(0, theta - level)


# --- the report --------------------------------------------------------------


@dataclass(frozen=True)
class Figures:
    """One window's threshold and what the attacker can add per window."""

    threshold: int
    day_allowance: int
    night_allowance: int


#: Calibrated figures for the default profile and budget: ``CALIBRATION_DAYS``
#: simulated days, seed ``SEED`` (``slow_sim.calibrated_figures``).
PINNED: dict[int, Figures] = {
    10: Figures(1540, 531, 1538),
    60: Figures(1547, 522, 1545),
    600: Figures(1748, 605, 1744),
    3600: Figures(2446, 789, 2438),
}
#: The night detector: one-hour window, threshold set from night behaviour.
PINNED_NIGHT = Figures(10, 0, 2)


def one_window_figures(
    profile: ActivityProfile, window_s: int, budget: Budget = DEFAULT_BUDGET
) -> Figures:
    """The same without a simulation, for a profile the reader has edited."""
    theta = threshold(profile, window_s, budget)
    return Figures(
        theta,
        allowance(profile, theta, window_s, budget),
        allowance(profile, theta, window_s, budget, "night"),
    )


def one_window_night(profile: ActivityProfile, budget: Budget = DEFAULT_BUDGET) -> Figures:
    theta = threshold(profile, HOUR, budget, "night")
    return Figures(theta, 0, allowance(profile, theta, HOUR, budget, "night"))


def is_calibrated(profile: ActivityProfile, budget: Budget = DEFAULT_BUDGET) -> bool:
    return profile == DEFAULT_PROFILE and budget == DEFAULT_BUDGET


def figures_for(profile: ActivityProfile, window_s: int, budget: Budget = DEFAULT_BUDGET) -> Figures:
    if is_calibrated(profile, budget):
        return PINNED[window_s]
    return one_window_figures(profile, window_s, budget)


def night_for(profile: ActivityProfile, budget: Budget = DEFAULT_BUDGET) -> Figures:
    return PINNED_NIGHT if is_calibrated(profile, budget) else one_window_night(profile, budget)


def window_rows(profile: ActivityProfile, budget: Budget = DEFAULT_BUDGET) -> list[dict]:
    rows = []
    for w in WINDOWS:
        f = figures_for(profile, w, budget)
        rows.append(
            dict(
                window_s=w,
                threshold=f.threshold,
                one_window_threshold=threshold(profile, w, budget),
                night_files=int(f.night_allowance * profile.night_s / w),
                day_files=int(f.day_allowance * profile.day_s / w),
                silent_night_files=silent_night_files(profile, f.threshold, w),
            )
        )
    return rows


#: The three detectors the reader can switch between.
DETECTORS = ("rate", "by-period", "daily-total")
#: How many separate thresholds each runs, each spending its own budget.
THRESHOLDS_RUN = {"rate": 1, "by-period": 2, "daily-total": 3}


def files_per_day(
    profile: ActivityProfile, detector: str, budget: Budget = DEFAULT_BUDGET
) -> tuple[int, int]:
    """``(night files, day files)`` the attacker writes unseen. ``rate`` is
    one one-hour threshold for all hours, ``by-period`` adds a night
    threshold, ``daily-total`` adds the whole day's count to both."""
    if detector not in DETECTORS:
        raise KeyError(detector)
    rate = figures_for(profile, HOUR, budget)
    by_day = int(rate.day_allowance * profile.day_s / HOUR)
    if detector == "rate":
        return int(rate.night_allowance * profile.night_s / HOUR), by_day
    night = night_for(profile, budget)
    by_night = int(min(night.night_allowance, rate.night_allowance) * profile.night_s / HOUR)
    if detector == "daily-total":
        by_day = min(by_day, daily_total(profile, budget)[1])
    return by_night, by_day


def days_to_reach(files: int, night: int, day: int) -> int | None:
    per_day = night + day
    return math.ceil(files / per_day) if per_day > 0 else None


def trace_implied(profile: ActivityProfile, rate: int, seconds: int,
                  budget: Budget = DEFAULT_BUDGET) -> dict:
    """What the trace's own signal (``rate`` files a second for ``seconds``)
    would do to the owner: its threshold and the share of working days on
    which the owner crosses it."""
    count = rate * seconds
    windows = profile.day_s / seconds
    share = 1.0 - (1.0 - exceedance(profile, seconds, count)) ** windows
    return dict(
        threshold=count,
        window_s=seconds,
        false_day_share=round(share, 4),
        false_lockouts_per_year=round(share * budget.working_days),
    )
