"""A micro-ring modulator's notch, its bias point and what drift costs it
(DCI-238). Pure: ``math`` only. Derivation: ``spec_ring_lock.md``.

One coordinate runs through it. ``offset`` is how far the ring's hot
resonance sits to the red of the laser, in picometres. Warming moves the
resonance red, so on the blue-side bias the twin uses (laser blue of the
resonance, ``offset > 0``) **warming moves the ring away from the laser and
cooling moves it toward the laser**. At ``offset == 0`` the notch's slope is
zero, and past it the slope has the other sign: the modulator inverts.

    notch          T(x) = 1 - A / (1 + x^2),        x = 2 offset / w
    slope          s(x) = x / (1 + x^2)^2           (constants dropped)
    best slope     x = 1 / sqrt(3), offset = w / (2 sqrt 3)
    self-heating   S(x) = S0 / (1 + x^2),           S0 = bus * absorbed * heating
    balance        drift * dT = (offset - offset*) - (S - S*)

The balance is explicit in the temperature, so nothing here iterates except
the inverse (offset from temperature), a bisection on a monotone branch.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .ring_constants import value

BEST_X = 1 / math.sqrt(3)


@dataclass(frozen=True)
class Ring:
    """One ring design and its operating point."""

    q: float = value("loaded_q")
    wavelength_nm: float = value("wavelength_nm")
    drift: float = value("drift_pm_per_k")
    heater: float = value("heater_pm_per_mw")
    heater_max: float = value("heater_max_mw")
    bias_x: float = value("bias_x")
    bus_mw: float = value("bus_mw")
    absorbed: float = value("peak_absorbed")
    absorbed_drift: float = value("absorbed_pm_per_mw")
    fab_offset: float = value("fab_offset_pm")

    def with_(self, **changes) -> "Ring":
        return replace(self, **changes)


def linewidth(r: Ring) -> float:
    """Full width at half depth, in pm."""
    return r.wavelength_nm * 1000 / r.q


def bias_offset(r: Ring) -> float:
    """How far the bias holds the resonance red of the laser, in pm."""
    return r.bias_x * linewidth(r) / 2


def slope(x: float) -> float:
    """The notch's slope against detuning, constants dropped."""
    return x / (1 + x * x) ** 2


def on_resonance_heating(r: Ring) -> float:
    """Self-heating shift with the laser on the resonance, in pm."""
    return r.bus_mw * r.absorbed * r.absorbed_drift


def self_heating(r: Ring, offset: float) -> float:
    return on_resonance_heating(r) / (1 + (2 * offset / linewidth(r)) ** 2)


def stiffness(r: Ring, x: float) -> float:
    """1 - dS/d(offset): how many pm of outside push move the ring one pm.
    Above 1 the ring resists (blue side); at or below 0 it has no stable
    rest there without a lock (red side, ``x < 0``)."""
    return 1 + 4 * on_resonance_heating(r) * x / (linewidth(r) * (1 + x * x) ** 2)


def red_side_power_limit(r: Ring) -> float:
    """Optical power, in mW, above which a red-side bias at the steepest
    point is unstable, and at which the notch first folds over. Both fall at
    x = 1/sqrt(3), where x / (1 + x^2)^2 has its maximum."""
    per_mw = r.absorbed * r.absorbed_drift
    return linewidth(r) * (1 + BEST_X**2) ** 2 / (4 * BEST_X) / per_mw


def kelvin_to_reach(r: Ring, offset: float) -> float:
    """Temperature change that carries an unlocked ring from its bias to
    ``offset``; negative is cooling."""
    start = bias_offset(r)
    push = (offset - start) - (self_heating(r, offset) - self_heating(r, start))
    return push / r.drift


def flip_kelvin(r: Ring) -> float:
    """How much an unlocked ring may cool before its slope changes sign."""
    return -kelvin_to_reach(r, 0.0)


def offset_after(r: Ring, kelvin: float) -> float | None:
    """Where an unlocked ring rests after the package moves by ``kelvin``.
    ``None`` once cooling has taken it through the centre."""
    if kelvin <= -flip_kelvin(r):
        return None
    lo, hi = 0.0, bias_offset(r) + max(kelvin, 0) * r.drift + linewidth(r)
    for _ in range(80):
        mid = (lo + hi) / 2
        if kelvin_to_reach(r, mid) < kelvin:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def penalty_db(r: Ring, offset: float | None) -> float:
    """Modulation lost against the bias point, in optical dB. Infinite at
    and past the flip. Slightly negative between a bias placed outside the
    steepest point and the steepest point itself."""
    if offset is None or offset <= 0:
        return math.inf
    return 10 * math.log10(slope(r.bias_x) / slope(2 * offset / linewidth(r)))


def penalty_at(r: Ring, kelvin: float) -> float:
    return penalty_db(r, offset_after(r, kelvin))


def tolerance_kelvin(r: Ring, db: float, cooling: bool) -> float:
    """Kelvin an unlocked ring may drift one way before it loses ``db``."""
    far = flip_kelvin(r) if cooling else 1_000.0
    steepest = kelvin_to_reach(r, BEST_X * linewidth(r) / 2)
    near = max(0.0, -steepest if cooling else steepest)
    for _ in range(80):
        mid = (near + far) / 2
        if penalty_at(r, -mid if cooling else mid) > db:
            far = mid
        else:
            near = mid
    return (near + far) / 2


def reach_kelvin(r: Ring, fabrication: bool = True) -> float:
    """The widest temperature band the heater can cancel for every ring at
    once: its whole range, less the spread the rings were made with."""
    span = r.heater_max * r.heater
    if fabrication:
        span -= 2 * r.fab_offset
    return span / r.drift


def heater_mw_for(r: Ring, kelvin: float) -> float:
    """Heater power one ring spends to cancel a swing of ``kelvin``."""
    return kelvin * r.drift / r.heater
