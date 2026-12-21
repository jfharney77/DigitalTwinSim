"""A transmit laser's wear, read from its module's own diagnostics (DCI-348).
Pure module: ``math`` only, and nothing here is random.

``twinkit.linkphy`` is the receiver's view of a link (margin to goodput).
This is the other end. A module holds its light constant by raising the
laser's drive current (automatic power control, APC), so a wearing laser
shows as a rising bias with flat light. The chain, one function per arrow:

    module temperature -> acceleration factor -> equivalent hours
    measured bias      -> bias corrected to the reference temperature
    corrected bias     -> relative rise D -> wear law D = A t_eq^m
    D past the headroom h -> optical loss -> electrical margin lost
    corrected bias, 28 days -> curvature t-statistic -> rapid degradation

What was read on 2026-12-19 and what stays an estimate is listed in
``PhysicsFabric/spec_laserlife.md``. In short: the 0.4 eV activation energy
and the 50 % end-of-life rise are conventions two laser life-test papers
quote; the square-root wear exponent, the laser's characteristic temperature,
the rapid-degradation term and every threshold of the detector are estimates.

The independent second implementation is ``tools/fabric_laser_tables.py``;
``twinkit/tests/test_laserlife.py`` compares the two.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

#: Boltzmann's constant in eV/K (CODATA 2018, exact since the 2019 SI).
K_BOLTZMANN_EV = 8.617333262e-5

KELVIN = 273.15

#: Electrical dB lost per optical dB, by what limits the receiver. A PIN
#: receiver limited by thermal noise has a photocurrent proportional to
#: optical power and a fixed noise, so SNR goes as power squared. Where shot
#: noise dominates the noise power grows with the light and SNR goes as power.
#: An APD sits between the two. Textbook limits, not a measurement.
RECEIVER_DB_PER_OPTICAL_DB = {"pin-thermal": 2.0, "shot-limited": 1.0}

DB_PER_NEPER = 10.0 / math.log(10.0)


# --- Temperature: acceleration and correction --------------------------------

def af(temp_c: float, t_ref_c: float = 50.0, ea_ev: float = 0.40) -> float:
    """Arrhenius acceleration factor of wear at ``temp_c`` against the
    reference temperature: exp[(Ea/k)(1/T_ref - 1/T)], temperatures in
    kelvin."""
    t = temp_c + KELVIN
    t_ref = t_ref_c + KELVIN
    if t <= 0.0 or t_ref <= 0.0:
        raise ValueError("temperature below absolute zero")
    return math.exp((ea_ev / K_BOLTZMANN_EV) * (1.0 / t_ref - 1.0 / t))


def t_eq(
    times_h: Sequence[float],
    temps_c: Sequence[float],
    t_ref_c: float = 50.0,
    ea_ev: float = 0.40,
    start_h: float = 0.0,
    junction_offset_k: float = 0.0,
) -> list[float]:
    """Equivalent hours at the reference temperature at each sample time.

    Each interval counts at the acceleration factor of the temperature at its
    end; the first sample carries ``start_h``, the equivalent hours already
    served before the record starts. ``junction_offset_k`` is the laser's
    rise over the module temperature the diagnostics report."""
    if len(times_h) != len(temps_c):
        raise ValueError("times and temperatures differ in length")
    out: list[float] = []
    total = start_h
    for i, (t, temp) in enumerate(zip(times_h, temps_c)):
        if i > 0:
            dt = t - times_h[i - 1]
            if dt < 0.0:
                raise ValueError("sample times must not go backwards")
            total += dt * af(temp + junction_offset_k, t_ref_c + junction_offset_k, ea_ev)
        out.append(total)
    return out


def _ols(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """Least-squares slope and intercept."""
    n = len(xs)
    if n < 2 or n != len(ys):
        raise ValueError("a line needs two or more paired samples")
    mx = math.fsum(xs) / n
    my = math.fsum(ys) / n
    sxx = math.fsum((x - mx) ** 2 for x in xs)
    if sxx == 0.0:
        raise ValueError("every sample has the same abscissa")
    slope = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return slope, my - slope * mx


def fit_t0(temps_c: Sequence[float], biases: Sequence[float]) -> float:
    """The module's effective characteristic temperature in kelvin: regress
    ln(bias) on temperature and invert the slope. Meant for the first two
    weeks of a record, before any wear trend can show. Raises when the bias
    does not rise with temperature, because then there is nothing to
    correct with."""
    slope, _ = _ols(temps_c, [math.log(b) for b in biases])
    if slope <= 0.0:
        raise ValueError("bias does not rise with temperature in this record")
    return 1.0 / slope


def correct_bias(bias: float, temp_c: float, t_ref_c: float, t0_k: float) -> float:
    """The bias this laser would draw at the reference temperature:
    I * exp[-(T - T_ref)/T0]."""
    return bias * math.exp(-(temp_c - t_ref_c) / t0_k)


# --- The wear law ------------------------------------------------------------

def wear(t_eq_h: float, a: float, m: float = 0.5) -> float:
    """Relative rise of the operating current after ``t_eq_h`` equivalent
    hours: D = A t^m."""
    if t_eq_h < 0.0:
        raise ValueError("negative time")
    return a * t_eq_h ** m


def time_to_rise(d: float, a: float, m: float = 0.5) -> float:
    """Equivalent hours at which the rise reaches ``d``."""
    if a <= 0.0 or d < 0.0:
        raise ValueError("needs a positive rate and a rise of zero or more")
    return (d / a) ** (1.0 / m)


@dataclass(frozen=True)
class WearFit:
    a: float            # the rate A, per hour^m
    m: float            # the exponent used
    se_a: float         # standard error of A
    sigma: float        # residual scatter of D about the fit
    m_fitted: bool      # False when m was held at the supplied value
    samples: int


def fit_wear(
    t_eq_h: Sequence[float],
    ds: Sequence[float],
    m_fixed: float | None = 0.5,
    clear_of: float = 0.0,
) -> WearFit:
    """Fit D = A t_eq^m to a record of relative rises.

    With ``m_fixed`` set, A is the least-squares line through the origin in
    x = t^m. With ``m_fixed=None`` the exponent is fitted too, from ln D
    against ln t over the samples whose D exceeds ``clear_of`` (the caller
    passes a few times the reading's scatter); A's standard error is then
    taken with that exponent held."""
    if len(t_eq_h) != len(ds) or len(ds) < 3:
        raise ValueError("needs three or more paired samples")
    m_fitted = False
    m = 0.5 if m_fixed is None else m_fixed
    if m_fixed is None:
        pairs = [(math.log(t), math.log(d)) for t, d in zip(t_eq_h, ds) if t > 0.0 and d > clear_of > 0.0]
        if len(pairs) >= 3 and len({p[0] for p in pairs}) >= 2:
            m, _ = _ols([p[0] for p in pairs], [p[1] for p in pairs])
            m_fitted = True
    xs = [t ** m for t in t_eq_h]
    sxx = math.fsum(x * x for x in xs)
    if sxx == 0.0:
        raise ValueError("every sample is at time zero")
    a = math.fsum(x * d for x, d in zip(xs, ds)) / sxx
    rss = math.fsum((d - a * x) ** 2 for x, d in zip(xs, ds))
    sigma = math.sqrt(rss / (len(ds) - 1))
    return WearFit(a=a, m=m, se_a=sigma / math.sqrt(sxx), sigma=sigma,
                   m_fitted=m_fitted, samples=len(ds))


def normal_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def p_ceiling(a: float, se_a: float, t_eq_h: float, h: float = 0.5, m: float = 0.5) -> float:
    """Probability that the rise is at or past the headroom ``h`` at
    ``t_eq_h`` equivalent hours, from the normal approximation to the fitted
    rate. With no uncertainty it is a step."""
    if t_eq_h <= 0.0:
        return 0.0
    x = t_eq_h ** m
    if se_a <= 0.0:
        return 1.0 if a * x >= h else 0.0
    return normal_cdf((a * x - h) / (se_a * x))


# --- Past the ceiling: what the receiver sees ---------------------------------

def optical_loss_db(d: float, h: float = 0.5) -> float:
    """Light lost once the current is pinned at I0(1+h) and the laser needs
    I0(1+d): 10 log10[(1+d)/(1+h)], zero while d <= h."""
    if d <= h:
        return 0.0
    return 10.0 * math.log10((1.0 + d) / (1.0 + h))


def rise_for_optical_loss(loss_db: float, h: float = 0.5) -> float:
    """The inverse: the rise at which ``loss_db`` of light is gone."""
    if loss_db < 0.0:
        raise ValueError("a loss is zero or more")
    return (1.0 + h) * 10.0 ** (loss_db / 10.0) - 1.0


def margin_drop_db(optical_db: float, receiver: str = "pin-thermal") -> float:
    """Electrical margin lost for an optical loss, by receiver type."""
    return RECEIVER_DB_PER_OPTICAL_DB[receiver] * optical_db


def time_ratio_to_optical_loss(loss_db: float = 1.0, h: float = 0.5, m: float = 0.5) -> float:
    """Time at which ``loss_db`` of light is gone, as a multiple of the time
    the laser took to reach its ceiling: [D(loss)/h]^(1/m)."""
    return (rise_for_optical_loss(loss_db, h) / h) ** (1.0 / m)


def margin_slope_at_ceiling(
    t_s: float, h: float = 0.5, m: float = 0.5, receiver: str = "pin-thermal"
) -> float:
    """Rate at which electrical margin falls just after the ceiling, in dB
    per unit of ``t_s`` (give ``t_s`` in days for dB per day). At the ceiling
    dD/dt = m h / t_s and the loss is 10 log10(1+D) plus a constant, so the
    slope is  -k (10/ln 10) m h / ((1+h) t_s)  with k dB per optical dB."""
    if t_s <= 0.0:
        raise ValueError("the ceiling time must be positive")
    k = RECEIVER_DB_PER_OPTICAL_DB[receiver]
    return -k * DB_PER_NEPER * m * h / ((1.0 + h) * t_s)


# --- Rapid degradation: the curvature test ------------------------------------

def _basis(n: int) -> tuple[list[float], list[float], float, float]:
    """Centred linear and quadratic polynomials on n equally spaced points,
    orthogonal to each other and to a constant, with their squared norms."""
    if n < 4:
        raise ValueError("a curvature test needs four or more samples")
    mid = (n - 1) / 2.0
    p1 = [i - mid for i in range(n)]
    c = (n * n - 1) / 12.0
    p2 = [(i - mid) ** 2 - c for i in range(n)]
    return p1, p2, n * (n * n - 1) / 12.0, n * (n * n - 1) * (n * n - 4) / 180.0


@dataclass(frozen=True)
class Quadratic:
    """y = level + slope x + gamma x^2 with x in sample steps and x = 0 at the
    LAST sample of the window."""
    level: float
    slope: float
    gamma: float
    se_gamma: float
    sigma: float

    @property
    def z(self) -> float:
        if self.se_gamma == 0.0:
            return math.inf if self.gamma > 0.0 else (-math.inf if self.gamma < 0.0 else 0.0)
        return self.gamma / self.se_gamma


def _fit_with(ys: Sequence[float], p1: list[float], p2: list[float], n1: float, n2: float) -> Quadratic:
    n = len(ys)
    mean = math.fsum(ys) / n
    dev = [y - mean for y in ys]
    b1 = math.fsum(p * d for p, d in zip(p1, dev)) / n1
    b2 = math.fsum(p * d for p, d in zip(p2, dev)) / n2
    rss = math.fsum(d * d for d in dev) - b1 * b1 * n1 - b2 * b2 * n2
    sigma = math.sqrt(max(rss, 0.0) / (n - 3))
    # Re-express about the last sample: u = x + mid, so x = u - mid there is
    # u = mid; y = mean + b1 u + b2 (u^2 - c).
    mid = (n - 1) / 2.0
    c = (n * n - 1) / 12.0
    return Quadratic(
        level=mean + b1 * mid + b2 * (mid * mid - c),
        slope=b1 + 2.0 * b2 * mid,
        gamma=b2,
        se_gamma=sigma / math.sqrt(n2),
        sigma=sigma,
    )


def quadratic_fit(ys: Sequence[float]) -> Quadratic:
    """Least-squares quadratic through equally spaced samples."""
    p1, p2, n1, n2 = _basis(len(ys))
    return _fit_with(ys, p1, p2, n1, n2)


def curvature_z(ys: Sequence[float]) -> float:
    """The curvature's t-statistic: gamma over its standard error, with the
    scatter estimated from the same window (n - 3 degrees of freedom)."""
    return quadratic_fit(ys).z


def curvature_series(ys: Sequence[float], window: int = 28) -> list[float]:
    """``curvature_z`` of each full sliding window; entry j is the window
    ending at sample j + window - 1."""
    if len(ys) < window:
        return []
    p1, p2, n1, n2 = _basis(window)
    return [_fit_with(ys[j:j + window], p1, p2, n1, n2).z for j in range(len(ys) - window + 1)]


def first_flag(zs: Sequence[float], z: float = 5.0, k: int = 3) -> int | None:
    """Index into ``zs`` of the first entry that completes ``k`` consecutive
    values above ``z``; None when there is none."""
    run = 0
    for i, v in enumerate(zs):
        run = run + 1 if v > z else 0
        if run >= k:
            return i
    return None


def flag_episodes(zs: Sequence[float], z: float = 5.0, k: int = 3) -> int:
    """How many separate runs of ``k`` or more consecutive values above ``z``."""
    run = 0
    count = 0
    for v in zs:
        run = run + 1 if v > z else 0
        if run == k:
            count += 1
    return count


def rapid_time_to_fail(
    fit: Quadratic, wear_slope: float = 0.0, fail_at: float = 0.3
) -> float | None:
    """Sample steps until a rapid term ((t - t_on)/tau)^2 reaches ``fail_at``,
    read from a window's quadratic fit of the relative bias.

    Locally the bias is  wear + ((x + age)/tau)^2  with x = 0 now and ``age``
    the steps since onset, so gamma = 1/tau^2 and the slope is the wear's own
    slope plus 2 age/tau^2. None when the fit does not curve upward. Zero
    when the term is already there."""
    if fit.gamma <= 0.0:
        return None
    tau = 1.0 / math.sqrt(fit.gamma)
    age = max(0.0, (fit.slope - wear_slope) / (2.0 * fit.gamma))
    return max(0.0, tau * math.sqrt(fail_at) - age)


# --- The swap rule -------------------------------------------------------------

def swap_threshold(
    c_job: float, c_emergency: float, c_labour: float, c_module: float, life_share: float
) -> float:
    """The probability of failing before the next window above which a
    planned swap is the cheaper choice:
    p (C_job + C_emergency) > C_labour + C_module r."""
    exposed = c_job + c_emergency
    if exposed <= 0.0:
        raise ValueError("an unplanned failure must cost something")
    return (c_labour + c_module * life_share) / exposed
