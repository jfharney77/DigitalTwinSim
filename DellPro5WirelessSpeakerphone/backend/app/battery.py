"""The SL525's battery as a ledger: pure arithmetic, no IO.

Dell's figures (``room.DELL_PAGE``, read 2026-12-19): Battery Chemistry
Lithium Polymer, Battery Capacity ``3200`` with no unit, 12 hours in talk
mode, 9 hours in music mode, a maximum recharge time of 2.50 hours, and a
charging power of 2.50 W minimum and 15 W maximum. Charger not included.

The twin reads the 3200 as milliamp-hours and assumes a 3.7 V nominal
cell, which is the usual lithium-polymer figure and is not on Dell's page.
Every watt below rests on that assumption and is labelled so.
"""

from __future__ import annotations

# Dell's.
CAPACITY_AS_LISTED = 3200
TALK_HOURS = 12.0
MUSIC_HOURS = 9.0
RECHARGE_HOURS = 2.5
CHARGE_W_MIN = 2.5
CHARGE_W_MAX = 15.0
WARRANTY_YEARS = 3

# The twin's assumptions.
CAPACITY_MAH = float(CAPACITY_AS_LISTED)  # the unit is assumed
NOMINAL_V = 3.7
#: The working day of the trace's last step.
DAY_CALL_HOURS = 6.0


def energy_wh() -> float:
    """3,200 mAh at 3.7 V: 11.84 Wh. An assumption twice over."""
    return CAPACITY_MAH / 1000 * NOMINAL_V


def talk_w() -> float:
    """Average draw in talk mode: the pack over Dell's 12 hours."""
    return energy_wh() / TALK_HOURS


def music_w() -> float:
    return energy_wh() / MUSIC_HOURS


def recharge_avg_w() -> float:
    """Average power into the pack over Dell's 2.5 hour recharge. It is well
    under the 15 W maximum, as a charge that tapers would be."""
    return energy_wh() / RECHARGE_HOURS


def used_wh(call_hours: float) -> float:
    return talk_w() * call_hours


def remaining_pct(call_hours: float) -> float:
    """Charge left after ``call_hours`` of calls from full. Because the draw
    is Dell's hours divided into the pack, this is 1 - hours / 12 whatever
    the unit of 3200 turns out to be."""
    return max(0.0, 100 * (1 - call_hours / TALK_HOURS))


def days_per_charge(call_hours_per_day: float) -> float:
    """Working days of calls one full charge covers."""
    if call_hours_per_day <= 0:
        raise ValueError("call hours per day must be positive")
    return TALK_HOURS / call_hours_per_day


def meetings_per_charge(meeting_hours: float) -> float:
    """Meetings of ``meeting_hours`` each that one full charge covers."""
    return days_per_charge(meeting_hours)
