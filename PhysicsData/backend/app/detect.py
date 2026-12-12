"""Anomaly detectors on seeded Gaussian noise (DCI-099). Pure.

The console watches one hourly metric per planted-issue channel. Under
``noise_mode = "gaussian"`` each sample is unit white noise drawn from a
counter-based hash of (hour, channel, seed), so the trace is still a pure
function of the scenario: no global random state, the same bytes on every
run, and a different ``noise_seed`` is a different draw.

Three detectors read the metric:

* **threshold** (today's knob): flag when ``|x| > k``, one flag per
  excursion, re-armed once the metric has been back inside the band for an
  hour. For white noise its in-control false-alarm chance per hour is
  ``p = 2(1 - Phi(k))``, so the mean time between false alarms is ``1/p``.
* **cusum**: ``S+ = max(0, S+ + x - kappa)``, ``S- = max(0, S- - x - kappa)``,
  flag when either exceeds ``h``, reset both on a flag. ``kappa = 0.25``.
* **ewma**: ``z = lam x + (1 - lam) z``, flag when ``|z| > L sqrt(lam/(2 - lam))``,
  reset on a flag. ``lam = 0.05``.

CUSUM's ``h`` and EWMA's ``L`` are chosen so their in-control mean time to a
false alarm (ARL0) equals the threshold detector's ``1/p`` for the same knob:
the three are compared at equal noise cost. The ``h``/``L`` <-> ARL0 tables
are pinned in ``detector_tables.py``, computed once by
``PhysicsData/scripts/make_detector_tables.py``; nothing is calibrated at run
time.
"""

from __future__ import annotations

import math

from .detector_tables import CUSUM_TABLE, EWMA_TABLE

CUSUM_KAPPA = 0.25     # sigma; half the shift a 1.2 sigma/day drift reaches in 10 h
EWMA_LAMBDA = 0.05

_MASK = (1 << 64) - 1


def _mix64(x: int) -> int:
    """splitmix64's finaliser: a bijective 64-bit avalanche."""
    x = (x + 0x9E3779B97F4A7C15) & _MASK
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & _MASK
    return x ^ (x >> 31)


def uniform(t: int, channel: int, seed: int) -> float:
    """A uniform draw in the open interval (0, 1) keyed by (t, channel, seed)."""
    h = _mix64(_mix64(_mix64(seed & _MASK) ^ (channel & _MASK)) ^ (t & _MASK))
    return ((h >> 11) + 0.5) / 9007199254740992.0   # 2**53


# Acklam's rational approximation to the inverse normal CDF, then one
# Halley step against math.erfc: accurate to about 1e-15.
_A = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
      1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
_B = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
      6.680131188771972e01, -1.328068155288572e01)
_C = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
      -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
_D = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
      3.754408661907416e00)
_P_LOW = 0.02425


def phi_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def inv_norm(u: float) -> float:
    if u < _P_LOW:
        q = math.sqrt(-2.0 * math.log(u))
        x = (((((_C[0] * q + _C[1]) * q + _C[2]) * q + _C[3]) * q + _C[4]) * q + _C[5]) / \
            ((((_D[0] * q + _D[1]) * q + _D[2]) * q + _D[3]) * q + 1.0)
    elif u <= 1.0 - _P_LOW:
        q = u - 0.5
        r = q * q
        x = (((((_A[0] * r + _A[1]) * r + _A[2]) * r + _A[3]) * r + _A[4]) * r + _A[5]) * q / \
            (((((_B[0] * r + _B[1]) * r + _B[2]) * r + _B[3]) * r + _B[4]) * r + 1.0)
    else:
        q = math.sqrt(-2.0 * math.log(1.0 - u))
        x = -(((((_C[0] * q + _C[1]) * q + _C[2]) * q + _C[3]) * q + _C[4]) * q + _C[5]) / \
            ((((_D[0] * q + _D[1]) * q + _D[2]) * q + _D[3]) * q + 1.0)
    e = phi_cdf(x) - u
    g = e * math.sqrt(2.0 * math.pi) * math.exp(x * x / 2.0)
    return x - g / (1.0 + x * g / 2.0)


def gauss(t: int, channel: int, seed: int) -> float:
    """Unit Gaussian noise for hour ``t`` on ``channel`` under ``seed``."""
    return inv_norm(uniform(t, channel, seed))


# --- The trade's two sides --------------------------------------------------

def tail_p(k: float) -> float:
    """Chance one unit-Gaussian sample lands outside +/- k: 2(1 - Phi(k))."""
    return math.erfc(k / math.sqrt(2.0))


def arl0_for_k(k: float) -> float:
    """The threshold detector's mean hours between false alarms, 1/p."""
    return 1.0 / tail_p(k)


def _interp(table: tuple[tuple[float, float], ...], arl0: float) -> float:
    """The table's parameter whose ARL0 is ``arl0``: linear in ln ARL0,
    extrapolated from the last two rows past either end."""
    target = math.log(arl0)
    rows = [(p, math.log(a)) for p, a in table]
    for (p0, a0), (p1, a1) in zip(rows, rows[1:]):
        if a0 <= target <= a1:
            return p0 + (p1 - p0) * (target - a0) / (a1 - a0)
    (p0, a0), (p1, a1) = (rows[0], rows[1]) if target < rows[0][1] else (rows[-2], rows[-1])
    return p0 + (p1 - p0) * (target - a0) / (a1 - a0)


def calibrate(detector: str, arl0: float) -> float:
    """``h`` (cusum) or ``L`` (ewma) whose in-control ARL0 is ``arl0`` hours."""
    if detector == "cusum":
        return _interp(CUSUM_TABLE, arl0)
    if detector == "ewma":
        return _interp(EWMA_TABLE, arl0)
    raise ValueError(f"no calibration for {detector!r}")


def limit_for(detector: str, k: float) -> float:
    """The alarm limit each detector uses for knob ``k``, in the units of
    its own statistic: k for the threshold, h for CUSUM, the EWMA band."""
    if detector == "threshold":
        return k
    if detector == "cusum":
        return calibrate("cusum", arl0_for_k(k))
    if detector == "ewma":
        return calibrate("ewma", arl0_for_k(k)) * math.sqrt(EWMA_LAMBDA / (2.0 - EWMA_LAMBDA))
    raise ValueError(f"unknown detector {detector!r}")


def initial_state(detector: str) -> tuple[float, float]:
    """(a, b): threshold (armed 1/0, unused), cusum (S+, S-), ewma (z, unused)."""
    return (1.0, 0.0) if detector == "threshold" else (0.0, 0.0)


def step(detector: str, state: tuple[float, float], x: float,
         limit: float) -> tuple[tuple[float, float], float, bool]:
    """One hour of one detector: (new state, statistic, flagged)."""
    a, b = state
    if detector == "threshold":
        stat = abs(x)
        outside = stat > limit
        fired = outside and a > 0.0
        return ((0.0 if outside else 1.0), 0.0), stat, fired
    if detector == "cusum":
        a = max(0.0, a + x - CUSUM_KAPPA)
        b = max(0.0, b - x - CUSUM_KAPPA)
        stat = max(a, b)
        if stat > limit:
            return (0.0, 0.0), stat, True
        return (a, b), stat, False
    if detector == "ewma":
        a = EWMA_LAMBDA * x + (1.0 - EWMA_LAMBDA) * a
        stat = abs(a)
        if stat > limit:
            return (0.0, 0.0), stat, True
        return (a, 0.0), stat, False
    raise ValueError(f"unknown detector {detector!r}")


def run(detector: str, xs: list[float], limit: float) -> list[int]:
    """Indices at which the detector flags over a series ``xs``."""
    state = initial_state(detector)
    out = []
    for i, x in enumerate(xs):
        state, _, fired = step(detector, state, x, limit)
        if fired:
            out.append(i)
    return out
