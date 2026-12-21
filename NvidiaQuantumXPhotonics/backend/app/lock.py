"""The loop that holds each ring at its bias with its heater (DCI-238). Pure.

A type-1 loop: the heater integrates the detuning error with bandwidth f.
While the heater is inside its range it follows a ramp of r K/s with a
steady lag of r / (2 pi f). A heater can only add heat, so the range is
0 to P_max: at 0 it cannot cool a hot ring, and at P_max it cannot warm a
cold one. Past either end the ring drifts unlocked from its bias by the
kelvins left over, and ``ring.offset_after`` says where it rests.

Every ring is set up at the middle of its package's band with its heater as
near the middle of the range as its fabrication offset allows, which is the
kindest choice for a wide band. The 576 offsets are spread evenly over plus
and minus the fabrication limit: a layout, not a measurement.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .engine import PORTS, lanes
from .package_thermal import Package, band, ramp
from .ring import Ring, flip_kelvin, penalty_at, reach_kelvin, tolerance_kelvin
from .ring_constants import value

LOOP_HZ = value("loop_hz")
FADE_DB = value("fade_db")


def lag_kelvin(ramp_k_per_s: float, loop_hz: float = LOOP_HZ) -> float:
    return ramp_k_per_s / (2 * math.pi * loop_hz)


def loop_hz_needed(ramp_k_per_s: float, tolerance_k: float) -> float:
    """The slowest loop that keeps a ramp's lag inside a tolerance."""
    return ramp_k_per_s / (2 * math.pi * tolerance_k)


def settling_to_hz(seconds: float) -> float:
    """A first-order loop's bandwidth from its time constant."""
    return 1 / (2 * math.pi * seconds)


@dataclass(frozen=True)
class RingState:
    """One ring at one package temperature, ``kelvin`` from where it was set
    up."""

    heater_mw: float
    # Kelvins the heater could not cancel; negative is too cold.
    unlocked_kelvin: float
    penalty_db: float
    flipped: bool


def park_mw(r: Ring, offset_pm: float) -> float:
    """Heater power at set-up for a ring made ``offset_pm`` too red."""
    return r.heater_max / 2 - offset_pm / r.heater


def hold(r: Ring, offset_pm: float, kelvin: float) -> RingState:
    """The lock's answer, settled, for one ring."""
    wanted = park_mw(r, offset_pm) - kelvin * r.drift / r.heater
    given = min(max(wanted, 0.0), r.heater_max)
    left = (given - wanted) * r.heater / r.drift
    db = 0.0 if left == 0 else penalty_at(r, left)
    return RingState(given, left, db, math.isinf(db))


def offsets(r: Ring, count: int | None = None) -> list[float]:
    n = lanes(PORTS) if count is None else count
    return [r.fab_offset * (2 * (i + 0.5) / n - 1) for i in range(n)]


@dataclass(frozen=True)
class LanesState:
    """All 576 rings at one package temperature."""

    heater_watts: float
    out_of_range: int
    faded: int
    flipped: int
    worst_penalty_db: float
    # Kelvins of further cooling the worst ring has before its slope flips,
    # with the lock lost this instant: what the lock stands between.
    flip_margin_k: float


def all_lanes(r: Ring, kelvin: float, lag: float = 0.0) -> LanesState:
    rows = [hold(r, o, kelvin) for o in offsets(r)]
    coldest = min(min(s.unlocked_kelvin, 0.0) for s in rows)
    return LanesState(
        heater_watts=math.fsum(s.heater_mw for s in rows) / 1000,
        out_of_range=sum(s.unlocked_kelvin != 0 for s in rows),
        faded=sum(s.penalty_db > FADE_DB for s in rows),
        flipped=sum(s.flipped for s in rows),
        worst_penalty_db=max(s.penalty_db for s in rows),
        flip_margin_k=max(0.0, flip_kelvin(r) + coldest - lag),
    )


@dataclass(frozen=True)
class Mechanisms:
    """Each mechanism as a share of its own limit; 1 is the limit."""

    watts: float
    lag: float
    reach: float

    def binding(self) -> str:
        """The mechanism nearest its limit."""
        table = {"watts": self.watts, "lag": self.lag, "reach": self.reach}
        return max(table, key=table.__getitem__)


def mechanisms(
    r: Ring, p: Package, budget_watts: float, loop_hz: float = LOOP_HZ
) -> Mechanisms:
    """The three candidate reasons on one scale: every heater flat out
    against the interface budget, the steepest ramp's lag against the colder
    0.5 dB tolerance, and the temperature band against the heater's reach."""
    full = lanes(PORTS) * r.heater_max / 1000
    return Mechanisms(
        watts=full / budget_watts,
        lag=lag_kelvin(ramp(p), loop_hz) / tolerance_kelvin(r, 0.5, cooling=True),
        reach=band(p) / reach_kelvin(r),
    )
