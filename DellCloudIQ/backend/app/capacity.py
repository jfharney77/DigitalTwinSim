"""Days to full, with the uncertainty left in (DCI-183). Pure and seeded.

Used capacity is a drifted Brownian motion sampled once a day: increments are
independent ``N(mu, sigma^2)``. The time to reach the remaining headroom is a
first passage with the inverse Gaussian law; the drift is not known, so the
predictive law integrates that law over ``N(mu_hat, sigma_hat^2 / n)``. The
order-by rule orders on the first day the predictive probability of filling
within the lead time reaches ``alpha``. A one-sided CUSUM restarts the slope
estimate when growth steps up. Derivations are in ``../../spec_capacity.md``.

Same purity rule as ``engine.py``: standard library maths and a seeded
generator, no clock, no IO. Every rate here is illustrative, and this is the
twin's model of the trade, not a description of how Dell AIOps forecasts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from statistics import median

CAPACITY_TB = 500.0
START_TB = 300.0
MU = 0.5
SIGMA = 1.5
MU_AFTER = 1.5
STEP_DAY = 200
LEAD_DAYS = 45
ALPHA = 0.05
WINDOW = 90
SEED = 181
#: The one array the page draws. The first seed from 181 up whose steady array
#: fills within 10% of day 400 with no false alarm and whose step array is first
#: flagged after the step. The run-out rates come from all the arrays, not this one.
DISPLAY_SEED = 194
HORIZON_DAYS = 3650
CUSUM_K = 1 / 3  # half the step it is tuned to catch, in sigmas
CUSUM_H = 5.0
RESTART_DAYS = 19  # about the expected detection delay
QUADRATURE_POINTS = 20
Z_BAND = 4.0  # standard errors beyond which the order test cannot pass


@dataclass(frozen=True)
class CapacitySeries:
    system_id: str
    capacity_tb: float
    used_tb: tuple[float, ...]  # one point a day, oldest first


@dataclass(frozen=True)
class Forecast:
    mu_hat: float
    sigma_hat: float
    window_days: int
    days_to_full_median: float | None  # None: beyond the horizon
    days_to_full_p10: float | None
    days_to_full_p90: float | None
    p_full_within_lead: float
    order_now: bool
    regime_change_day: int | None  # index into used_tb of the last alarm


# --- the first-passage law -------------------------------------------------

def phi(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def log_phi(z: float) -> float:
    """log of the normal CDF, finite far into the lower tail."""
    if z > -20.0:
        return math.log(phi(z))
    r = 1.0 / (z * z)
    series = 1.0 - r + 3.0 * r * r - 15.0 * r**3
    return -0.5 * z * z - math.log(-z) - 0.5 * math.log(2.0 * math.pi) + math.log(series)


def fp_cdf(d: float, mu: float, sigma: float, t: float) -> float:
    """P(T <= t), T the first time the motion reaches d; any sign of mu."""
    if d <= 0:
        return 1.0
    if t <= 0:
        return 0.0
    s = sigma * math.sqrt(t)
    # exp(2 mu d / sigma^2) overflows on its own, so add the logs first.
    mirrored = math.exp(2.0 * mu * d / (sigma * sigma) + log_phi((-d - mu * t) / s))
    return min(1.0, phi((mu * t - d) / s) + mirrored)


@lru_cache(maxsize=None)
def hermite_nodes(points: int = QUADRATURE_POINTS) -> tuple[tuple[float, float], ...]:
    """(z, weight) pairs for E[f(Z)], Z standard normal (Gauss-Hermite)."""
    nodes: list[tuple[float, float]] = []
    x = 0.0
    for i in range((points + 1) // 2):
        if i == 0:
            x = math.sqrt(2 * points + 1) - 1.85575 * (2 * points + 1) ** (-1 / 6)
        elif i == 1:
            x -= 1.14 * points**0.426 / x
        elif i == 2:
            x = 1.86 * x - 0.86 * nodes[0][0]
        elif i == 3:
            x = 1.91 * x - 0.91 * nodes[1][0]
        else:
            x = 2.0 * x - nodes[i - 2][0]
        for _ in range(100):
            p1, p2 = math.pi**-0.25, 0.0
            for j in range(1, points + 1):
                p1, p2 = x * math.sqrt(2.0 / j) * p1 - math.sqrt((j - 1) / j) * p2, p1
            slope = math.sqrt(2.0 * points) * p2
            dx = p1 / slope
            x -= dx
            if abs(dx) < 1e-14:
                break
        nodes.append((x, 2.0 / (slope * slope)))
    scale = math.sqrt(math.pi)
    half = [(math.sqrt(2.0) * x, w / scale) for x, w in nodes]
    return tuple(half) + tuple((-z, w) for z, w in half[: points // 2])


def predictive_cdf(d: float, mu_hat: float, sigma_hat: float, n: float, t: float) -> float:
    """P(T <= t) with the slope's standard error sigma_hat / sqrt(n) included."""
    if d <= 0:
        return 1.0
    se = sigma_hat / math.sqrt(n)
    return min(1.0, sum(w * fp_cdf(d, mu_hat + se * z, sigma_hat, t) for z, w in hermite_nodes()))


def predictive_quantile(
    d: float, mu_hat: float, sigma_hat: float, n: float, q: float, horizon: float = HORIZON_DAYS
) -> float | None:
    """The day by which the array is full with probability q; None if the
    predictive law does not get there inside the horizon."""
    if d <= 0:
        return 0.0
    if predictive_cdf(d, mu_hat, sigma_hat, n, horizon) < q:
        return None
    lo, hi = 0.0, horizon
    while hi - lo > 0.05:
        mid = 0.5 * (lo + hi)
        if predictive_cdf(d, mu_hat, sigma_hat, n, mid) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- estimating the slope, and noticing when it changes --------------------

def mean_sd(values) -> tuple[float, float]:
    n = len(values)
    mean = math.fsum(values) / n
    return mean, math.sqrt(math.fsum((v - mean) ** 2 for v in values) / (n - 1))


def cusum(increments, mu0: float, sd0: float, k: float = CUSUM_K, h: float = CUSUM_H) -> int | None:
    """Index of the first increment at which the one-sided upward CUSUM passes h."""
    s = 0.0
    for i, delta in enumerate(increments):
        s = max(0.0, s + (delta - mu0) / sd0 - k)
        if s > h:
            return i
    return None


class SlopeTracker:
    """The rolling window over the daily increments, with the CUSUM restart.

    ``history`` increments are known on day 0; ``advance`` adds one day. The
    CUSUM's baseline is the current stretch's first ``window`` increments, and
    on an alarm the stretch restarts from the last RESTART_DAYS of them.
    """

    def __init__(self, history, window: int = WINDOW, restart_on_alarm: bool = True):
        self.inc = list(history)
        self.window = window
        self.restart = restart_on_alarm
        self.start = 0
        self.s = 0.0
        self.alarm: int | None = None  # day of the last alarm
        self.day = 0
        self._base: tuple[int, int, float, float] | None = None
        self._sums = (0, 0, 0.0, 0.0)  # window lo, hi, sum, sum of squares

    def advance(self, delta: float) -> None:
        self.day += 1
        self.inc.append(delta)
        if not self.restart:
            return
        lo, hi = self.start, min(len(self.inc) - 1, self.start + self.window)
        if self._base is None or self._base[:2] != (lo, hi):
            self._base = (lo, hi) + mean_sd(self.inc[lo:hi])
        _, _, mu0, sd0 = self._base
        self.s = max(0.0, self.s + (delta - mu0) / sd0 - CUSUM_K)
        if self.s > CUSUM_H:
            self.start = len(self.inc) - RESTART_DAYS
            self.s = 0.0
            self.alarm = self.day

    def estimate(self) -> tuple[float, float, int]:
        """(mu_hat, sigma_hat, n) over the active window. The sums slide with
        the window, so a day costs the same however long the window is."""
        hi = len(self.inc)
        lo = max(self.start, hi - self.window)
        old_lo, old_hi, total, squares = self._sums
        if lo < old_lo or lo > old_hi:
            old_lo, old_hi, total, squares = lo, lo, 0.0, 0.0
        for v in self.inc[old_hi:hi]:
            total += v
            squares += v * v
        for v in self.inc[old_lo:lo]:
            total -= v
            squares -= v * v
        self._sums = (lo, hi, total, squares)
        n = hi - lo
        return total / n, math.sqrt(max(squares - total * total / n, 0.0) / (n - 1)), n


def could_order(d: float, mu_hat: float, sigma_hat: float, n: int, lead: float) -> bool:
    """False when P(T <= lead) is certainly under 1 in 10,000, so the
    quadrature can be skipped. Every alpha the twin offers is far above that."""
    fast = max(mu_hat + Z_BAND * sigma_hat / math.sqrt(n), 0.0)
    return d <= fast * lead + Z_BAND * sigma_hat * math.sqrt(lead)


def forecast(
    series: CapacitySeries,
    lead_days: int = LEAD_DAYS,
    alpha: float = ALPHA,
    *,
    window: int = WINDOW,
    restart_on_alarm: bool = True,
) -> Forecast:
    """The forecast on the series' last day."""
    used = series.used_tb
    inc = [b - a for a, b in zip(used, used[1:])]
    history = min(window, len(inc))
    tracker = SlopeTracker(inc[:history], window, restart_on_alarm)
    for delta in inc[history:]:
        tracker.advance(delta)
    mu_hat, sigma_hat, n = tracker.estimate()
    d = series.capacity_tb - used[-1]
    p = predictive_cdf(d, mu_hat, sigma_hat, n, lead_days)
    q = [predictive_quantile(d, mu_hat, sigma_hat, n, level) for level in (0.1, 0.5, 0.9)]
    return Forecast(
        mu_hat=mu_hat,
        sigma_hat=sigma_hat,
        window_days=n,
        days_to_full_p10=q[0],
        days_to_full_median=q[1],
        days_to_full_p90=q[2],
        p_full_within_lead=p,
        order_now=p >= alpha,
        regime_change_day=None if tracker.alarm is None else history + tracker.alarm,
    )


# --- simulated arrays ------------------------------------------------------

_MASK = (1 << 64) - 1


class Gaussian:
    """A seeded normal stream: splitmix64 uniforms through Box-Muller. The
    engine carries its own generator so that the same seed gives the same
    arrays in every interpreter, the browser's included."""

    def __init__(self, seed: int):
        self.state = seed & _MASK

    def uniform(self) -> float:
        """In (0, 1]."""
        self.state = (self.state + 0x9E3779B97F4A7C15) & _MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
        return (((z ^ (z >> 31)) >> 11) + 1) / (1 << 53)

    def draw(self, mu: float, sigma: float) -> float:
        radius = math.sqrt(-2.0 * math.log(self.uniform()))
        return mu + sigma * radius * math.cos(2.0 * math.pi * self.uniform())

@dataclass(frozen=True)
class Path:
    """One simulated array: ``increments[:history]`` end on day 0 at START_TB,
    the rest are days 1, 2, ... up to the day it fills."""

    increments: tuple[float, ...]
    history: int
    fill_day: int


@lru_cache(maxsize=4)
def make_paths(paths: int, step: bool = False, history: int = WINDOW, seed: int = SEED) -> tuple[Path, ...]:
    rng = Gaussian(seed)
    out = []
    for _ in range(paths):
        inc = [rng.draw(MU, SIGMA) for _ in range(history)]
        used, day = START_TB, 0
        while used < CAPACITY_TB:
            day += 1
            delta = rng.draw(MU_AFTER if step and day > STEP_DAY else MU, SIGMA)
            inc.append(delta)
            used += delta
        out.append(Path(tuple(inc), history, day))
    return tuple(out)


@dataclass(frozen=True)
class Rule:
    kind: str  # "predictive" | "plain"
    alpha: float = ALPHA
    multiple: int = 1  # plain rule: order when d / mu_hat <= multiple * lead
    restart_on_alarm: bool = False


@dataclass(frozen=True)
class PolicyResult:
    run_out: float
    median_spare_days: float
    median_order_day: float | None


def order_day(path: Path, rule: Rule, lead: int, window: int = WINDOW) -> int | None:
    """The day this rule orders on this array; None if it fills first."""
    tracker = SlopeTracker(path.increments[: path.history], window, rule.restart_on_alarm)
    used = START_TB
    for day in range(path.fill_day):
        if day:
            delta = path.increments[path.history + day - 1]
            tracker.advance(delta)
            used += delta
        mu_hat, sigma_hat, n = tracker.estimate()
        d = CAPACITY_TB - used
        if rule.kind == "plain":
            if mu_hat > 0 and d / mu_hat <= rule.multiple * lead:
                return day
        elif could_order(d, mu_hat, sigma_hat, n, lead):
            if predictive_cdf(d, mu_hat, sigma_hat, n, lead) >= rule.alpha:
                return day
    return None


def simulate_policy(
    rule: Rule,
    lead: int = LEAD_DAYS,
    *,
    paths: int = 600,
    step: bool = False,
    window: int = WINDOW,
    seed: int = SEED,
) -> PolicyResult:
    """Run one ordering rule over many simulated arrays. The order lands
    ``lead`` days after it is placed; filling before then is running out."""
    outs, spare, orders = 0, [], []
    for path in make_paths(paths, step, window, seed):
        day = order_day(path, rule, lead, window)
        if day is None:
            outs += 1
            spare.append(-lead)
            continue
        orders.append(day)
        spare.append(path.fill_day - (day + lead))
        outs += path.fill_day < day + lead
    return PolicyResult(outs / paths, median(spare), median(orders) if orders else None)


# --- the one array the page draws ------------------------------------------

@dataclass(frozen=True)
class Day:
    day: int
    used_tb: float
    mu_hat: float
    p10: float | None
    p50: float | None
    p90: float | None


def example_path(step: bool) -> Path:
    return make_paths(1, step, seed=DISPLAY_SEED)[0]


def example_series(step: bool, until_day: int) -> CapacitySeries:
    """The drawn array up to ``until_day``, history included."""
    path = example_path(step)
    used = [START_TB]
    for delta in reversed(path.increments[: path.history]):
        used.append(used[-1] - delta)
    used.reverse()
    for delta in path.increments[path.history : path.history + until_day]:
        used.append(used[-1] + delta)
    return CapacitySeries("example-array", CAPACITY_TB, tuple(used))


@lru_cache(maxsize=4)
def example_days(step: bool) -> tuple[tuple[Day, ...], int | None]:
    """Every day of the drawn array until it fills, and the CUSUM alarm day."""
    path = example_path(step)
    tracker = SlopeTracker(path.increments[: path.history])
    used, days, first_alarm = START_TB, [], None
    for day in range(path.fill_day):
        if day:
            delta = path.increments[path.history + day - 1]
            tracker.advance(delta)
            used += delta
        if first_alarm is None:
            first_alarm = tracker.alarm
        mu_hat, sigma_hat, n = tracker.estimate()
        q = [predictive_quantile(CAPACITY_TB - used, mu_hat, sigma_hat, n, x) for x in (0.1, 0.5, 0.9)]
        days.append(Day(day, used, mu_hat, *q))
    return tuple(days), first_alarm


def false_alarm_share(paths: int = 600) -> float:
    """Share of steady arrays on which the detector alarms at least once before
    they fill. Nothing stepped, so every one of these alarms is false."""
    alarmed = 0
    for path in make_paths(paths):
        tracker = SlopeTracker(path.increments[: path.history])
        for delta in path.increments[path.history : path.history + path.fill_day - 1]:
            tracker.advance(delta)
            if tracker.alarm is not None:
                alarmed += 1
                break
    return alarmed / paths


def one_day_row(headroom: float, lead: int, mu: float = MU, sigma: float = SIGMA) -> tuple:
    """(plain days to full, P with mu known, then with n = 365, 90, 30 days)."""
    return (headroom / mu, fp_cdf(headroom, mu, sigma, lead)) + tuple(
        predictive_cdf(headroom, mu, sigma, n, lead) for n in (365, 90, 30)
    )
