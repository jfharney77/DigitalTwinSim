"""Fan tones and a hard drive's write rate (DCI-323). Pure module: ``math``
only, and nothing here is random.

A fan's blade-pass tone shakes the drive carrier. The drive's track-following
loop rejects most of the motion, and what is left has to stay inside the
write-inhibit limit, or the drive stops writing and comes back to the same
servo wedge one revolution later. The chain, one function per arrow:

    fan rpm            -> blade-pass frequency          blade_pass_hz
    frequency          -> carrier's gain at its mode    carrier_gain
    rpm, gain          -> rotational acceleration       alpha_rad_s2
    acceleration       -> head displacement off track   displacement_nm
    displacement       -> residual after the servo      sensitivity, residual_nm
    residual + runout  -> chance a wedge is off limit   exceed_prob
    that chance        -> fraction of the quiet rate    eta
    eta over all rpm   -> the band to stay out of       skip_band
    band + inlet       -> which edge the fans run at    skip_decision

Every default in ``VibrationConfig`` is an estimate. What was read from a
published source on 2026-12-19, and how far each default sits from it, is in
``DellPowerScaleH710/spec_fan_vibration.md``. The rpm values move with the
carrier's natural frequency and the blade count; the shape (a band, a write
cliff, reads spared) does not.

``eta`` assumes wedge aborts are independent. They are not when the tone
dominates: an abort comes back exactly one revolution later, when the tone's
phase has moved by ``f_bp / f_spindle`` turns. ``simulate_wedges`` is the
wedge-by-wedge count that does not assume it; the caller supplies the noise
so this module stays pure. The independent second implementation is
``tools/h710_vibration_tables.py``; ``twinkit/tests/test_vibration.py``
compares the two.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Iterator

TWO_PI = 2.0 * math.pi


@dataclass(frozen=True)
class VibrationConfig:
    """Every field is an estimate (see the module docstring)."""

    fan_blades: int = 7
    carrier_fn_hz: float = 900.0
    carrier_zeta: float = 0.08
    #: rad/s^2 at 1,000 rpm before the carrier's gain; sets 3.0 at 6,000 rpm.
    k_alpha: float = 0.0343
    head_radius_m: float = 0.032
    servo_fc_hz: float = 1400.0
    servo_zeta: float = 0.4
    track_pitch_nm: float = 45.0
    write_limit_frac: float = 0.15
    read_limit_frac: float = 0.30
    runout_frac: float = 0.033
    wedges: int = 420
    spindle_rpm: int = 7200
    #: Fraction of the residual left after rotational-vibration feed-forward
    #: (accelerometers on the drive's board steering the actuator). 1.0 is a
    #: drive without it. ``calibrate_ff_gain`` fits it to a published point.
    ff_gain: float = 1.0

    @property
    def write_limit_nm(self) -> float:
        return self.write_limit_frac * self.track_pitch_nm

    @property
    def read_limit_nm(self) -> float:
        return self.read_limit_frac * self.track_pitch_nm

    @property
    def runout_nm(self) -> float:
        return self.runout_frac * self.track_pitch_nm

    @property
    def revolution_ms(self) -> float:
        return 60_000.0 / self.spindle_rpm


DEFAULT = VibrationConfig()


def blade_pass_hz(fan_rpm: float, blades: int) -> float:
    return blades * fan_rpm / 60.0


def carrier_gain(f_hz: float, fn_hz: float, zeta: float) -> float:
    """Transmissibility of one damped mode: 1 well below ``fn_hz``, about
    ``1 / (2 zeta)`` at it, falling above."""
    r = f_hz / fn_hz
    damp = (2.0 * zeta * r) ** 2
    return math.sqrt(1.0 + damp) / math.sqrt((1.0 - r * r) ** 2 + damp)


def alpha_rad_s2(fan_rpm: float, cfg: VibrationConfig = DEFAULT) -> float:
    """Rotational acceleration at the drive. The forcing goes as speed
    squared; the carrier's mode shapes it."""
    f = blade_pass_hz(fan_rpm, cfg.fan_blades)
    return cfg.k_alpha * (fan_rpm / 1000.0) ** 2 * carrier_gain(
        f, cfg.carrier_fn_hz, cfg.carrier_zeta)


def displacement_nm(alpha: float, f_hz: float, head_radius_m: float) -> float:
    """Off-track motion of a tone: the angle is ``alpha / omega^2`` and the
    head sits ``head_radius_m`` from the pivot."""
    return head_radius_m * alpha / (TWO_PI * f_hz) ** 2 * 1e9


def sensitivity(f_hz: float, fc_hz: float, zeta: float) -> float:
    """Fraction of a disturbance the track-following loop leaves, as a
    second-order high-pass with crossover ``fc_hz``."""
    r = f_hz / fc_hz
    return r * r / math.sqrt((1.0 - r * r) ** 2 + (2.0 * zeta * r) ** 2)


def residual_nm(fan_rpm: float, cfg: VibrationConfig = DEFAULT) -> float:
    """Off-track amplitude the head is left with at this fan speed."""
    if fan_rpm <= 0:
        return 0.0
    f = blade_pass_hz(fan_rpm, cfg.fan_blades)
    return alpha_rad_s2(fan_rpm, cfg) * residual_per_alpha_nm(f, cfg)


def residual_per_alpha_nm(f_hz: float, cfg: VibrationConfig = DEFAULT) -> float:
    """Residual in nm for 1 rad/s^2 at ``f_hz``."""
    return cfg.ff_gain * sensitivity(f_hz, cfg.servo_fc_hz, cfg.servo_zeta) * displacement_nm(
        1.0, f_hz, cfg.head_radius_m)


def random_residual_per_alpha_nm(f_lo_hz: float, f_hi_hz: float,
                                 cfg: VibrationConfig = DEFAULT, steps: int = 4000) -> float:
    """RMS residual in nm for 1 rad/s^2 RMS of random vibration whose power
    is spread evenly over ``f_lo_hz`` to ``f_hi_hz`` (midpoint rule)."""
    h = (f_hi_hz - f_lo_hz) / steps
    power = sum(residual_per_alpha_nm(f_lo_hz + (i + 0.5) * h, cfg) ** 2 for i in range(steps))
    return math.sqrt(power / steps)


def eta_random(alpha_rms: float, f_lo_hz: float, f_hi_hz: float, limit_nm: float,
               cfg: VibrationConfig = DEFAULT) -> float:
    """Fraction of the quiet rate under band-limited random vibration. The
    residual is Gaussian, so it adds to the runout in quadrature."""
    res = alpha_rms * random_residual_per_alpha_nm(f_lo_hz, f_hi_hz, cfg)
    sigma = math.sqrt(cfg.runout_nm ** 2 + res ** 2)
    return 1.0 / (1.0 + cfg.wedges * 2.0 * _q(limit_nm / sigma))


def calibrate_ff_gain(alpha_rms: float, f_lo_hz: float, f_hi_hz: float, target_eta: float,
                      cfg: VibrationConfig = DEFAULT) -> float:
    """``ff_gain`` at which ``alpha_rms`` of random vibration over the band
    leaves writes at exactly ``target_eta``. A drive whose maker promises
    more than ``target_eta`` there has a gain no larger than this."""
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        trial = VibrationConfig(**{**cfg.__dict__, "ff_gain": mid})
        if eta_random(alpha_rms, f_lo_hz, f_hi_hz, trial.write_limit_nm, trial) > target_eta:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _q(x: float) -> float:
    """Upper tail of the standard normal."""
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def exceed_prob(amp_nm: float, limit_nm: float, sigma_nm: float, steps: int = 720) -> float:
    """Chance that a tone of amplitude ``amp_nm`` plus Gaussian runout of
    deviation ``sigma_nm`` is outside ``limit_nm``, averaged over the tone's
    phase (midpoint rule; the integrand is periodic, so it converges fast)."""
    if amp_nm == 0.0:
        return 2.0 * _q(limit_nm / sigma_nm)
    total = 0.0
    for i in range(steps):
        s = amp_nm * math.sin(TWO_PI * (i + 0.5) / steps)
        total += _q((limit_nm - s) / sigma_nm) + _q((limit_nm + s) / sigma_nm)
    return total / steps


def eta(amp_nm: float, limit_nm: float, sigma_nm: float, wedges: int) -> float:
    """Fraction of the quiet rate, if aborts were independent: the run of
    good wedges is geometric and each abort costs one revolution."""
    return 1.0 / (1.0 + wedges * exceed_prob(amp_nm, limit_nm, sigma_nm))


def write_eta(fan_rpm: float, cfg: VibrationConfig = DEFAULT) -> float:
    return eta(residual_nm(fan_rpm, cfg), cfg.write_limit_nm, cfg.runout_nm, cfg.wedges)


def read_eta(fan_rpm: float, cfg: VibrationConfig = DEFAULT) -> float:
    return eta(residual_nm(fan_rpm, cfg), cfg.read_limit_nm, cfg.runout_nm, cfg.wedges)


def alpha_for_eta(target: float, f_hz: float, limit_nm: float,
                  cfg: VibrationConfig = DEFAULT) -> float:
    """Acceleration at ``f_hz`` that brings ``eta`` down to ``target``."""
    per = residual_per_alpha_nm(f_hz, cfg)
    lo, hi = 0.0, 4.0 * limit_nm / per
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if eta(mid * per, limit_nm, cfg.runout_nm, cfg.wedges) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def worst_rpm(cfg: VibrationConfig = DEFAULT, lo: int = 1000, hi: int = 20000) -> int:
    """Fan speed with the largest residual, to the rpm."""
    best = max(range(lo, hi + 1, 10), key=lambda n: residual_nm(n, cfg))
    return max(range(best - 10, best + 11), key=lambda n: residual_nm(n, cfg))


def _crossing(f: Callable[[float], float], inside: float, outside: float) -> float:
    for _ in range(60):
        mid = (inside + outside) / 2.0
        if f(mid) < 0:
            inside = mid
        else:
            outside = mid
    return (inside + outside) / 2.0


def skip_band(cfg: VibrationConfig = DEFAULT, floor: float = 0.9,
              lo: int = 1000, hi: int = 20000) -> tuple[float, float] | None:
    """Fan speeds between which writes are below ``floor`` of the quiet rate,
    by bisection on each side of the worst speed. None if they never are.
    The upper edge is ``hi`` if writes have not recovered by then."""
    worst = worst_rpm(cfg, lo, hi)
    g = lambda n: write_eta(n, cfg) - floor
    if g(worst) >= 0:
        return None
    low = _crossing(g, worst, lo) if g(lo) >= 0 else float(lo)
    high = _crossing(g, worst, hi) if g(hi) >= 0 else float(hi)
    return low, high


def fan_power_ratio(rpm_to: float, rpm_from: float) -> float:
    """Fan affinity law: shaft power goes as speed cubed."""
    return (rpm_to / rpm_from) ** 3


def drive_temp_c(fan_rpm: float, inlet_c: float, rise_ref_c: float, rpm_ref: float) -> float:
    """Drive temperature with airflow proportional to fan speed."""
    return inlet_c + rise_ref_c * rpm_ref / fan_rpm


@dataclass(frozen=True)
class SkipDecision:
    demanded_rpm: float
    run_rpm: float
    choice: str  # "demanded", "hold-low", "jump-high"
    drive_temp_c: float
    fan_power_ratio: float  # against running the demanded speed


def skip_decision(demanded_rpm: float, band: tuple[float, float] | None, inlet_c: float,
                  drive_max_c: float, rise_ref_c: float, rpm_ref: float) -> SkipDecision:
    """A fan curve that will not sit inside the band: hold the low edge if
    the drives stay cool enough there, otherwise jump to the high edge."""
    if band is None or not band[0] < demanded_rpm < band[1]:
        run, choice = demanded_rpm, "demanded"
    elif drive_temp_c(band[0], inlet_c, rise_ref_c, rpm_ref) <= drive_max_c:
        run, choice = band[0], "hold-low"
    else:
        run, choice = band[1], "jump-high"
    return SkipDecision(
        demanded_rpm=demanded_rpm,
        run_rpm=run,
        choice=choice,
        drive_temp_c=drive_temp_c(run, inlet_c, rise_ref_c, rpm_ref),
        fan_power_ratio=fan_power_ratio(run, demanded_rpm),
    )


def skip_with_hysteresis(demands: list[float], band: tuple[float, float],
                         hysteresis_rpm: float = 200.0) -> list[float]:
    """Speeds a skip-band controller runs for a sequence of demanded speeds.
    Once it sits on an edge it stays there until the demand has cleared the
    band by ``hysteresis_rpm``, or crossed past the band's middle toward the
    other edge, so a demand hovering at an edge does not make it hunt."""
    lo, hi = band
    mid = (lo + hi) / 2.0
    held: float | None = None
    out: list[float] = []
    for n in demands:
        if n < lo - hysteresis_rpm or n > hi + hysteresis_rpm:
            held = None
        elif held is None:
            if lo < n < hi:
                held = lo if n < mid else hi
        elif held == lo and n > mid + hysteresis_rpm:
            held = hi
        elif held == hi and n < mid - hysteresis_rpm:
            held = lo
        if held is None:
            out.append(n)
        elif held == lo:
            out.append(min(n, lo))
        else:
            out.append(max(n, hi))
    return out


def simulate_wedges(amp_nm: float, f_hz: float, limit_nm: float, sigma_nm: float,
                    wedges: int, spindle_rpm: float, revs: int,
                    normals: Iterator[float]) -> float:
    """Fraction of the quiet rate, counted wedge by wedge. ``normals`` yields
    standard normal draws (the caller owns the seed). An off-limit wedge
    waits one revolution and tries the same wedge again."""
    dt = 1.0 / (wedges * spindle_rpm / 60.0)
    target = revs * wedges
    t = 0.0
    written = 0
    while written < target:
        x = amp_nm * math.sin(TWO_PI * f_hz * t) + sigma_nm * next(normals)
        if abs(x) > limit_nm:
            t += wedges * dt
        else:
            written += 1
            t += dt
    return target * dt / t
