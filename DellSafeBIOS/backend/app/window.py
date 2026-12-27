"""The blind window (DCI-155): how long an altered BIOS goes unseen.

The trace waits for the next scheduled off-host verification after the
alteration, up to 24 hours, and uses that as its worst case. This module
gives the whole distribution of the **blind window**, the time from the
alteration to the first verdict that sees it, from three facts the twin
already carries:

* checks run every ``T`` hours (Dell documents 24 as the default);
* a security assessment also runs 15 minutes after Windows starts (Dell's
  support article 000225839). Whether that assessment includes BIOS
  verification is this twin's reading: the same article's no-network log
  lists "BIOS Verification : 13", so the twin counts it, and says so;
* a check made while the device is offline ends with code 13 and no verdict.

Model. The alteration lands at a uniform point of the check interval, so the
first scheduled check after it is ``U ~ Uniform(0, T)`` away and later ones
follow every ``T``. Boots after the alteration are a Poisson process of rate
``rho`` per hour, each followed ``delay`` hours later by a check. Every check,
scheduled or boot-time, independently fails (offline) with probability ``q``.
Nothing retries a failed check early: Dell documents no retry after code 13,
so the next chance is the next scheduled or boot-time check. (A retry when
the network returns is a design option the twin can name, not a feature.)

Then the probability that the alteration is still unseen at ``t`` is

    S(t) = [ (r/T) q^(m+1) + (1 - r/T) q^m ] * exp(-rho (1-q) max(0, t - delay))

with ``t = m T + r``; the mean is the integral of ``S`` and a percentile is
where ``S`` falls to ``1 - p``. Special cases in closed form:

    mean_periodic(T, q)        = T/2 + T q / (1 - q)
    mean_with_boots(T, rho, 0) = (1/rho) (1 - (1 - e^(-rho T)) / (rho T))

``simulate_window`` is a seeded Monte Carlo over the same model, the
reference the closed forms and the numerical integral are checked against.
It carries its own small generator (splitmix64), so the module stays pure.

Offline checks are not independent in life (a laptop away for a week fails
every check that week), so the ``q`` model understates the tail. Units are
hours throughout; ``rho`` is boots per hour.
"""

from __future__ import annotations

from math import exp, log

HOURS_PER_DAY = 24.0

#: Dell's documented default interval between BIOS verifications, hours.
DEFAULT_INTERVAL_H = 24.0
#: Dell's support article: an assessment runs 15 minutes after Windows starts.
BOOT_CHECK_DELAY_H = 0.25

#: What the pages read on 2026-12-10 say about each piece of the model.
DOCUMENTED = {
    "interval": (
        "documented: BIOS verification runs every 24 hours by default (Dell "
        "Trusted Device guide). Whether the interval can be changed, and to "
        "what, was not found in the pages read; the planner's other "
        "intervals are what-ifs."
    ),
    "boot_check": (
        "documented with an inference: a security assessment runs fifteen "
        "minutes after Windows startup (Dell KB 000225839). That the "
        "assessment includes BIOS verification is this twin's reading of the "
        "same article, whose no-network log lists 'BIOS Verification : 13'."
    ),
    "offline": (
        "documented: with no connection BIOS verification ends with code 13, "
        "Network Connectivity Error (Dell KB 000225839, KB 000130811)."
    ),
    "retry": (
        "not documented: no automatic retry after code 13 was found; the "
        "model waits for the next check. Retrying when the network returns "
        "is a design option, not a Dell feature."
    ),
}


# --- closed forms --------------------------------------------------------------


def mean_periodic(interval_h: float, q: float = 0.0) -> float:
    """Mean blind window with scheduled checks only: T/2 + T q / (1 - q)."""
    _check(interval_h, 0.0, q, 0.0)
    return interval_h / 2 + interval_h * q / (1 - q)


def mean_with_boots(interval_h: float, rho: float, delay_h: float = 0.0) -> float:
    """Mean blind window with scheduled and boot-time checks, all online.

    Exact for any delay: the integral of (1 - t/T) * exp(-rho (t - d)^+)
    over [0, T]. With ``delay_h = 0`` this is
    (1/rho) (1 - (1 - e^(-rho T)) / (rho T))."""
    _check(interval_h, rho, 0.0, delay_h)
    T, d = interval_h, min(delay_h, interval_h)
    if rho == 0:
        return T / 2
    head = d - d * d / (2 * T)
    span = T - d
    c = 1 - d / T
    e = exp(-rho * span)
    tail = c * (1 - e) / rho - (1 - e * (1 + rho * span)) / (rho * rho * T)
    return head + tail


def mean_with_retry(interval_h: float, q: float, offline_spell_h: float) -> float:
    """The design option Dell does not document: a code-13 check retried as
    soon as the network returns, offline spells of mean length d.
    Mean T/2 + q d."""
    _check(interval_h, 0.0, q, 0.0)
    return interval_h / 2 + q * offline_spell_h


# --- the general case by integration -------------------------------------------


def survival(t: float, interval_h: float, rho: float, q: float, delay_h: float) -> float:
    """P(the alteration is still unseen t hours after it was made)."""
    if t <= 0:
        return 1.0
    m = int(t // interval_h)
    r = t - m * interval_h
    scheduled = (r / interval_h) * q ** (m + 1) + (1 - r / interval_h) * q ** m
    boots = exp(-rho * (1 - q) * max(0.0, t - delay_h))
    return scheduled * boots


def _segments(interval_h: float, q: float, delay_h: float) -> list[tuple[float, float]]:
    """Integration segments: one per interval until q^m is negligible, split
    at the boot-check delay where S has a kink."""
    if q == 0:
        n = 1
    else:
        n = int(log(1e-13) / log(q)) + 2
    cuts = sorted({k * interval_h for k in range(n + 1)} | ({delay_h} if 0 < delay_h < n * interval_h else set()))
    return list(zip(cuts, cuts[1:]))


def _segment_integral(a: float, b: float, interval_h: float, rho: float, q: float, delay_h: float) -> float:
    """Exact integral of S over [a, b], a segment inside one interval and on
    one side of the boot-check delay: S is (A + B t), times exp(-lam (t - d))
    past the delay."""
    m = int(((a + b) / 2) // interval_h)
    qm, qm1 = q ** m, q ** (m + 1)
    B = -(qm - qm1) / interval_h
    A = qm - B * m * interval_h
    lam = rho * (1 - q)
    if b <= delay_h or lam == 0:
        return A * (b - a) + B * (b * b - a * a) / 2

    def F(t: float) -> float:
        return -exp(-lam * (t - delay_h)) * ((A + B * t) / lam + B / (lam * lam))

    return F(b) - F(a)


def window_mean(interval_h: float, rho: float = 0.0, q: float = 0.0, delay_h: float = BOOT_CHECK_DELAY_H) -> float:
    """Mean blind window, hours: the exact integral of ``survival``."""
    _check(interval_h, rho, q, delay_h)
    return sum(
        _segment_integral(a, b, interval_h, rho, q, delay_h)
        for a, b in _segments(interval_h, q, delay_h)
    )


def window_percentile(
    p: float, interval_h: float, rho: float = 0.0, q: float = 0.0, delay_h: float = BOOT_CHECK_DELAY_H
) -> float:
    """The blind window that a share ``p`` of alterations end within."""
    _check(interval_h, rho, q, delay_h)
    target = 1 - p
    lo, hi = 0.0, interval_h
    while survival(hi, interval_h, rho, q, delay_h) > target:
        hi *= 2
    for _ in range(80):
        mid = (lo + hi) / 2
        if survival(mid, interval_h, rho, q, delay_h) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# --- seeded Monte Carlo --------------------------------------------------------


class _SplitMix64:
    """A tiny deterministic generator, so the module needs no ``random``."""

    MASK = (1 << 64) - 1

    def __init__(self, seed: int) -> None:
        self.state = seed & self.MASK

    def uniform(self) -> float:
        self.state = (self.state + 0x9E3779B97F4A7C15) & self.MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        z ^= z >> 31
        return (z >> 11) * (1.0 / (1 << 53))


def simulate_window(
    interval_h: float,
    rho: float = 0.0,
    q: float = 0.0,
    delay_h: float = BOOT_CHECK_DELAY_H,
    n: int = 200_000,
    seed: int = 3,
) -> dict[str, float]:
    """Seeded Monte Carlo of the blind window: mean, p95 and max, hours."""
    _check(interval_h, rho, q, delay_h)
    rng = _SplitMix64(seed)
    samples: list[float] = []
    for _ in range(n):
        t = interval_h * rng.uniform()
        while rng.uniform() < q:
            t += interval_h
        if rho > 0:
            boot = 0.0
            while True:
                boot += -log(1.0 - rng.uniform()) / rho
                if boot + delay_h >= t:
                    break
                if rng.uniform() >= q:
                    t = boot + delay_h
                    break
        samples.append(t)
    samples.sort()
    return {
        "mean": sum(samples) / n,
        "p95": samples[min(n - 1, int(0.95 * n))],
        "max": samples[-1],
    }


# --- planning ------------------------------------------------------------------


def checks_per_day(devices: int, interval_h: float, rho: float = 0.0) -> float:
    """Verifications sent per day across a fleet, offline attempts included."""
    return devices * (HOURS_PER_DAY / interval_h + rho * HOURS_PER_DAY)


def interval_for(
    target_mean_h: float,
    rho: float = 0.0,
    q: float = 0.0,
    delay_h: float = BOOT_CHECK_DELAY_H,
    choices: tuple[float, ...] = tuple(float(h) for h in range(1, 25)),
) -> dict[str, float] | None:
    """The longest interval among ``choices`` (whole hours by default; Dell
    publishes no list of allowed values) whose mean window meets the target,
    and the checks per device per day it costs. ``None`` if none does."""
    best = None
    for T in sorted(choices):
        if window_mean(T, rho, q, delay_h) < target_mean_h:
            best = T
    if best is None:
        return None
    return {
        "interval_h": best,
        "mean_h": window_mean(best, rho, q, delay_h),
        "p95_h": window_percentile(0.95, best, rho, q, delay_h),
        "checks_per_device_per_day": checks_per_day(1, best, rho),
    }


def _check(interval_h: float, rho: float, q: float, delay_h: float) -> None:
    if not interval_h > 0:
        raise ValueError("interval must be positive")
    if rho < 0 or delay_h < 0:
        raise ValueError("boot rate and delay must not be negative")
    if not 0 <= q < 1:
        raise ValueError("offline share must be in [0, 1)")


#: The spec's worked table: (interval h, boots per day, offline share).
WORKED_CASES: tuple[tuple[float, float, float], ...] = (
    (24, 0, 0.0),
    (24, 1, 0.0),
    (24, 1 / 7, 0.0),
    (24, 0, 0.3),
    (24, 1, 0.3),
    (12, 0, 0.3),
    (8, 0, 0.3),
    (4, 0, 0.3),
)


def summary(interval_h: float, boots_per_day: float, q: float, delay_h: float = BOOT_CHECK_DELAY_H) -> dict[str, float]:
    """Mean, p95 and p99 of the blind window (exact integral), and its cost."""
    rho = boots_per_day / HOURS_PER_DAY
    return {
        "interval_h": interval_h,
        "boots_per_day": boots_per_day,
        "offline_share": q,
        "mean_h": window_mean(interval_h, rho, q, delay_h),
        "p95_h": window_percentile(0.95, interval_h, rho, q, delay_h),
        "p99_h": window_percentile(0.99, interval_h, rho, q, delay_h),
        "checks_per_device_per_day": checks_per_day(1, interval_h, rho),
    }
