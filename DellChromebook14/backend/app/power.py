"""The twin's estimates and the arithmetic on them. Pure; no IO.

Nothing in this module is Dell's except the three inputs it imports: 45 Wh,
65 W, and the two charge points (80 percent in an hour, 35 percent in 20
minutes). Every other number is an estimate and is served with that label.

The charge model, in full:

* A charge mode is a constant power into the pack, set by Dell's point for
  that mode on the pack's rated 45 Wh: ExpressCharge 0.80 x 45 / 1 h = 36 W,
  Boost 0.35 x 45 / (1/3 h) = 47.25 W. An aged pack is charged at the same
  watts and so fills sooner.
* Boost's figure covers the first 35 percent only. Above 35 percent a pack on
  Boost charges at the ExpressCharge power (the twin's assumption).
* Above 80 percent the power tapers in proportion to what is left to fill,
  with a floor of a tenth of the ExpressCharge or standard power.
* Wall watts are pack watts over the charge efficiency and the adapter
  efficiency.
"""

from __future__ import annotations

import math

from .profiles import ADAPTER_W, BATTERY_WH, BOOST_POINT, EXPRESS_POINT

#: Estimates, each shown beside the result it produces.
CHARGE_EFFICIENCY = 0.95     # adapter output to energy stored in the pack
ADAPTER_EFFICIENCY = 0.90    # wall to adapter output
WALL_TO_PACK = ADAPTER_EFFICIENCY * CHARGE_EFFICIENCY
STANDARD_C = 0.40            # standard charging, share of the pack an hour
TAPER_FROM = 0.80            # constant power below, taper above
TAPER_FLOOR = 0.10           # the taper's lowest share of the constant power

#: The classroom circuit (inputs; a US 15 A outlet and the 80 percent figure).
VOLTS = 120.0
BREAKER_A = 15.0
CONTINUOUS_FRACTION = 0.80
CART_UNITS = 30

MODES = ("standard", "express", "boost")

#: A school day, in order: (id, label, hours, watts). All estimates for an
#: N150-class machine; hours are multiples of a quarter.
SCHOOL_DAY = (
    ("browse", "Browsing and documents", 2.0, 5.5),
    ("call", "Video call", 1.0, 8.0),
    ("read", "Reading, screen on", 2.0, 4.0),
    ("sleep", "Lid closed, sleep", 3.0, 0.3),
)

#: A heavier day, for the Boost scenarios: packs come back below 35 percent.
LONG_DAY = (
    ("browse", "Browsing and documents", 3.0, 5.5),
    ("call", "Video call", 2.0, 8.0),
    ("read", "Reading, screen on", 2.0, 4.0),
    ("sleep", "Lid closed, sleep", 1.0, 0.3),
)

HEALTHS = (100, 90, 80)


def day_wh(day=SCHOOL_DAY) -> float:
    return sum(hours * watts for _, _, hours, watts in day)


def usable_wh(health_pct: float) -> float:
    return BATTERY_WH * health_pct / 100.0


def left_wh(health_pct: float, day=SCHOOL_DAY) -> float:
    return usable_wh(health_pct) - day_wh(day)


def boost_w() -> float:
    share, minutes = BOOST_POINT
    return share * BATTERY_WH / (minutes / 60.0)


def express_w() -> float:
    share, minutes = EXPRESS_POINT
    return share * BATTERY_WH / (minutes / 60.0)


def standard_w() -> float:
    return STANDARD_C * BATTERY_WH


def mode_w(mode: str) -> float:
    """Constant power into one pack at the start of a charge in ``mode``."""
    if mode == "boost":
        return boost_w()
    if mode == "express":
        return express_w()
    if mode == "standard":
        return standard_w()
    raise KeyError(mode)


def pack_w(mode: str, soc: float) -> float:
    """Watts into one pack at state of charge ``soc`` (0 to 1 of what the
    pack now holds when full)."""
    if soc >= 1.0:
        return 0.0
    base = mode_w("express" if mode == "boost" else mode)
    if soc >= TAPER_FROM:
        return base * max(TAPER_FLOOR, (1.0 - soc) / (1.0 - TAPER_FROM))
    if mode == "boost" and soc < BOOST_POINT[0]:
        return boost_w()
    return base


def wall_w(pack_watts: float) -> float:
    return pack_watts / WALL_TO_PACK


def limit_w(volts: float = VOLTS, breaker_a: float = BREAKER_A,
            fraction: float = CONTINUOUS_FRACTION) -> float:
    return volts * breaker_a * fraction


def max_units(mode: str, watts_available: float) -> int:
    """Most units that can start a charge in ``mode`` at once."""
    return math.floor(watts_available / wall_w(mode_w(mode)) + 1e-9)


def adapter_output_w(mode: str) -> float:
    """What one adapter delivers at the mode's constant power."""
    return mode_w(mode) / CHARGE_EFFICIENCY


assert adapter_output_w("boost") < ADAPTER_W
