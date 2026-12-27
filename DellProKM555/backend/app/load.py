"""What the KM555 keyboard and mouse draw from their cells, as closed forms.

Pure: no FastAPI, no IO, no clock, no randomness. Everything the trace, the
claims page, the use cases and the sliders show about microamps, milliamp-
hours and months is computed here (the sliders by a TypeScript copy that
``tests/test_frontend_fixture.py`` holds to this module).

Whose numbers these are. Dell's page gives one battery figure for the pair,
"Up to 36 months of battery life", with the footnote "Based on Dell analysis
of battery life usage model calculations, Apr 2024. Results vary depending on
use, operating conditions and other factors." It does not say what the usage
model is, and it gives no current for either device. So the 36 months is
Dell's and every current, charge and hour below is the twin's estimate; each
entry in :data:`CONSTANTS` says which it is.

The model. Two devices, two different bills.

The keyboard runs straight from two AAA cells in series. It is awake or
asleep, and a keystroke adds two short radio packets::

    keyboard mAh/day = awake_h * I_awake + (24 - awake_h) * I_sleep
                       + keystrokes * Q_key / 3.6e6

A keystroke is ``Q_key`` = 12 microcoulombs; an hour awake between keystrokes
is 150 uA x 3,600 s = 540,000 microcoulombs, 45,000 keystrokes' worth. That
ratio is the twin's one idea: the keyboard's life is set by the hours it
stays awake, not by the work done on it.

The mouse runs from one AA cell through a boost converter to a 3 V rail, so
the cell gives up ``k = 3.0 / (1.5 * eta)`` milliamp-hours for each one the
electronics use. Its optical sensor draws milliamps whenever it moves::

    mouse mAh/day = k * (move_h * I_move + (awake_h - move_h) * I_idle
                         + (24 - awake_h) * I_sleep)

Days the desk is not in use are spent asleep. A week is ``active_days`` of
the first kind and the rest of the second, and

    months = capacity / (weekly mAh / 7) / 30.44
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from . import cells

_PAGE = f"Dell US product page, KM555, read {cells.READ_ON}"
_OURS = "The twin's estimate. Dell publishes no figure."

HOURS_PER_DAY = 24.0
DAYS_PER_WEEK = 7.0
#: Average days in a month, as the catalog item's arithmetic uses it.
DAYS_PER_MONTH = 30.44
#: Microcoulombs in a milliamp-hour.
UC_PER_MAH = 3.6e6

# --- Dell's figures (read) -------------------------------------------------

#: Dell: "Up to 36 months of battery life". One figure for both devices.
CLAIM_MONTHS = 36.0
#: Dell's footnote to that figure, in full.
CLAIM_FOOTNOTE = (
    "Based on Dell analysis of battery life usage model calculations, Apr "
    "2024. Results vary depending on use, operating conditions and other "
    "factors."
)

# --- the twin's estimates --------------------------------------------------

#: Keyboard awake between keystrokes: matrix scan and a radio link kept up.
KB_AWAKE_UA = 150.0
#: Either device asleep, waiting for a key or a movement to wake it.
SLEEP_UA = 5.0
#: One keystroke: two 1 ms packets at 6 mA (key down, key up).
KEY_PACKETS = 2
KEY_PACKET_MS = 1.0
KEY_PACKET_MA = 6.0
Q_KEY_UC = KEY_PACKETS * KEY_PACKET_MS * KEY_PACKET_MA  # ms x mA = microcoulombs
#: Mouse moving: optical sensor tracking and the radio reporting, at 3 V.
MOUSE_MOVE_UA = 1800.0
#: Mouse awake and still, at 3 V.
MOUSE_IDLE_UA = 50.0
#: The mouse's rail and its boost converter's efficiency.
RAIL_V = 3.0
BOOST_ETA = 0.85

# --- the default desk (estimates) -----------------------------------------

AWAKE_H = 8.0
KEYSTROKES = 10_000.0
MOVE_H = 0.5
ACTIVE_DAYS = 5.0


class KeyboardDay(NamedTuple):
    """One day's charge from the keyboard's cells, mAh, by what took it."""

    awake: float
    asleep: float
    keystrokes: float

    @property
    def total(self) -> float:
        return self.awake + self.asleep + self.keystrokes


class MouseDay(NamedTuple):
    """One day's charge from the mouse's cell, mAh, by what took it. The
    first three are what an ideal converter would pass on (twice the rail's
    charge, because the cell is at half the rail's voltage); ``boost_loss``
    is what the real one adds."""

    moving: float
    idle: float
    asleep: float
    boost_loss: float

    @property
    def total(self) -> float:
        return self.moving + self.idle + self.asleep + self.boost_loss


def _hours(awake_h: float, part_h: float = 0.0) -> None:
    if not 0.0 <= awake_h <= HOURS_PER_DAY:
        raise ValueError("awake hours must be between 0 and 24")
    if not 0.0 <= part_h <= awake_h:
        raise ValueError("a device cannot move for longer than it is awake")


def _days(active_days: float) -> None:
    if not 0.0 <= active_days <= DAYS_PER_WEEK:
        raise ValueError("active days must be between 0 and 7")


def keyboard_day(awake_h: float = AWAKE_H, keystrokes: float = KEYSTROKES,
                 awake_ua: float = KB_AWAKE_UA, sleep_ua: float = SLEEP_UA,
                 q_key_uc: float = Q_KEY_UC) -> KeyboardDay:
    """One day with ``awake_h`` hours awake and ``keystrokes`` typed."""
    _hours(awake_h)
    if keystrokes < 0 or awake_ua < 0 or sleep_ua < 0 or q_key_uc < 0:
        raise ValueError("counts and currents cannot be negative")
    return KeyboardDay(
        awake=awake_h * awake_ua / 1000.0,
        asleep=(HOURS_PER_DAY - awake_h) * sleep_ua / 1000.0,
        keystrokes=keystrokes * q_key_uc / UC_PER_MAH,
    )


def keyboard_week(awake_h: float = AWAKE_H, keystrokes: float = KEYSTROKES,
                  active_days: float = ACTIVE_DAYS, awake_ua: float = KB_AWAKE_UA,
                  sleep_ua: float = SLEEP_UA, q_key_uc: float = Q_KEY_UC,
                  typing_days: float | None = None) -> KeyboardDay:
    """One week: ``active_days`` awake for ``awake_h`` hours, the rest
    asleep. Keystrokes fall on ``typing_days`` of them (all, by default), so
    a keyboard left awake over a weekend nobody types on is
    ``active_days=7, typing_days=5``."""
    _days(active_days)
    typed = active_days if typing_days is None else typing_days
    if not 0.0 <= typed <= active_days:
        raise ValueError("typing days cannot exceed active days")
    on = keyboard_day(awake_h, 0.0, awake_ua, sleep_ua, q_key_uc)
    off = keyboard_day(0.0, 0.0, awake_ua, sleep_ua, q_key_uc)
    rest = DAYS_PER_WEEK - active_days
    return KeyboardDay(
        awake=active_days * on.awake,
        asleep=active_days * on.asleep + rest * off.asleep,
        keystrokes=typed * keystrokes * q_key_uc / UC_PER_MAH,
    )


def boost_factor(eta: float = BOOST_ETA, rail_v: float = RAIL_V,
                 cell_v: float | None = None) -> float:
    """Milliamp-hours the cell gives up for each one the rail delivers."""
    v = cells.MOUSE_PACK.v_nominal if cell_v is None else cell_v
    if not 0.0 < eta <= 1.0 or rail_v <= 0 or v <= 0:
        raise ValueError("efficiency must be in (0, 1] and voltages positive")
    return rail_v / (v * eta)


def mouse_day(move_h: float = MOVE_H, awake_h: float = AWAKE_H,
              move_ua: float = MOUSE_MOVE_UA, idle_ua: float = MOUSE_IDLE_UA,
              sleep_ua: float = SLEEP_UA, eta: float = BOOST_ETA) -> MouseDay:
    """One day with ``awake_h`` hours awake, ``move_h`` of them moving."""
    _hours(awake_h, move_h)
    if move_ua < 0 or idle_ua < 0 or sleep_ua < 0:
        raise ValueError("currents cannot be negative")
    ideal = boost_factor(1.0)
    moving = ideal * move_h * move_ua / 1000.0
    idle = ideal * (awake_h - move_h) * idle_ua / 1000.0
    asleep = ideal * (HOURS_PER_DAY - awake_h) * sleep_ua / 1000.0
    loss = (moving + idle + asleep) * (1.0 / eta - 1.0)
    if not 0.0 < eta <= 1.0:
        raise ValueError("efficiency must be in (0, 1]")
    return MouseDay(moving=moving, idle=idle, asleep=asleep, boost_loss=loss)


def mouse_week(move_h: float = MOVE_H, awake_h: float = AWAKE_H,
               active_days: float = ACTIVE_DAYS, move_ua: float = MOUSE_MOVE_UA,
               idle_ua: float = MOUSE_IDLE_UA, sleep_ua: float = SLEEP_UA,
               eta: float = BOOST_ETA) -> MouseDay:
    _days(active_days)
    on = mouse_day(move_h, awake_h, move_ua, idle_ua, sleep_ua, eta)
    off = mouse_day(0.0, 0.0, move_ua, idle_ua, sleep_ua, eta)
    rest = DAYS_PER_WEEK - active_days
    return MouseDay(*(active_days * a + rest * b for a, b in zip(on, off)))


def months(capacity_mah: float, week_mah: float) -> float:
    """Months a cell of ``capacity_mah`` lasts at ``week_mah`` a week."""
    if capacity_mah <= 0 or week_mah <= 0:
        raise ValueError("capacity and weekly draw must be positive")
    return capacity_mah / (week_mah / DAYS_PER_WEEK) / DAYS_PER_MONTH


def keyboard_months(awake_h: float = AWAKE_H, keystrokes: float = KEYSTROKES,
                    active_days: float = ACTIVE_DAYS, awake_ua: float = KB_AWAKE_UA,
                    typing_days: float | None = None) -> float:
    week = keyboard_week(awake_h, keystrokes, active_days, awake_ua, typing_days=typing_days)
    return months(cells.KEYBOARD_PACK.capacity_mah, week.total)


def mouse_months(move_h: float = MOVE_H, awake_h: float = AWAKE_H,
                 active_days: float = ACTIVE_DAYS) -> float:
    return months(cells.MOUSE_PACK.capacity_mah, mouse_week(move_h, awake_h, active_days).total)


def implied_ua(capacity_mah: float, claim_months: float = CLAIM_MONTHS) -> float:
    """The average current, at the cell, that empties ``capacity_mah`` in
    ``claim_months``: what a run-time claim says once a capacity is assumed."""
    if capacity_mah <= 0 or claim_months <= 0:
        raise ValueError("capacity and months must be positive")
    return capacity_mah / (claim_months * DAYS_PER_MONTH * HOURS_PER_DAY) * 1000.0


def week_mah_for(capacity_mah: float, claim_months: float = CLAIM_MONTHS) -> float:
    """The weekly draw at which the cell lasts exactly ``claim_months``."""
    return implied_ua(capacity_mah, claim_months) / 1000.0 * HOURS_PER_DAY * DAYS_PER_WEEK


def keyboard_awake_h_for(claim_months: float = CLAIM_MONTHS, keystrokes: float = KEYSTROKES,
                         active_days: float = ACTIVE_DAYS) -> float:
    """Hours awake on each active day at which the keyboard lasts exactly
    ``claim_months``. The weekly draw is linear in the hours, so this is one
    division. Raises if no number of hours between 0 and 24 does it."""
    _days(active_days)
    if active_days == 0:
        raise ValueError("with no active days the hours awake change nothing")
    zero = keyboard_week(0.0, keystrokes, active_days).total
    per_hour = active_days * (KB_AWAKE_UA - SLEEP_UA) / 1000.0
    hours = (week_mah_for(cells.KEYBOARD_PACK.capacity_mah, claim_months) - zero) / per_hour
    if not 0.0 <= hours <= HOURS_PER_DAY:
        raise ValueError("no number of hours awake reaches that life")
    return hours


def mouse_move_h_for(claim_months: float = CLAIM_MONTHS, awake_h: float = AWAKE_H,
                     active_days: float = ACTIVE_DAYS) -> float:
    """Hours of movement on each active day at which the mouse lasts exactly
    ``claim_months``. Linear in the hours, so one division."""
    _days(active_days)
    if active_days == 0:
        raise ValueError("with no active days the movement changes nothing")
    zero = mouse_week(0.0, awake_h, active_days).total
    per_hour = active_days * boost_factor() * (MOUSE_MOVE_UA - MOUSE_IDLE_UA) / 1000.0
    hours = (week_mah_for(cells.MOUSE_PACK.capacity_mah, claim_months) - zero) / per_hour
    if not 0.0 <= hours <= awake_h:
        raise ValueError("no amount of movement reaches that life")
    return hours


def keystroke_share(awake_h: float = AWAKE_H, keystrokes: float = KEYSTROKES,
                    active_days: float = ACTIVE_DAYS) -> float:
    """Share of the keyboard's weekly charge that the keystrokes take."""
    week = keyboard_week(awake_h, keystrokes, active_days)
    return week.keystrokes / week.total


def keystrokes_per_awake_hour() -> float:
    """Keystrokes whose charge equals one hour awake between keystrokes."""
    return KB_AWAKE_UA * 3600.0 / Q_KEY_UC


def cells_per_year(cell_count: int, life_months: float, desks: int = 1) -> float:
    """Cells a year for ``desks`` devices that each take ``cell_count`` cells
    every ``life_months``."""
    if cell_count < 1 or life_months <= 0 or desks < 0:
        raise ValueError("need at least one cell, a positive life and no negative desks")
    return desks * cell_count * 12.0 / life_months


@dataclass(frozen=True)
class Constant:
    """One figure the model uses, with whose it is."""

    id: str
    label: str
    value: float
    unit: str
    estimated: bool
    reason: str


CONSTANTS: tuple[Constant, ...] = (
    Constant("claim-months", "Battery life, one figure for both devices", CLAIM_MONTHS, "months",
             False, f'"Up to 36 months of battery life". {_PAGE}. The footnote names a usage model and does not describe it.'),
    Constant("keyboard-cells", "Cells in the keyboard", float(cells.KEYBOARD_CELL_COUNT), "x AAA",
             False, f'"2 x AAA Batteries for Keyboard", package contents. {_PAGE}.'),
    Constant("mouse-cells", "Cells in the mouse", float(cells.MOUSE_CELL_COUNT), "x AA",
             False, f'"1 x AA for Mouse", package contents. {_PAGE}.'),
    Constant("aaa-mah", "AAA capacity", cells.AAA.capacity_mah, "mAh", True,
             "An alkaline AAA at a drain under a milliamp, to 0.8 V. Dell does not name the chemistry or a capacity. " + _OURS),
    Constant("aa-mah", "AA capacity", cells.AA.capacity_mah, "mAh", True,
             "An alkaline AA at a drain under a milliamp, to 0.8 V. " + _OURS),
    Constant("cell-cutoff", "Voltage a cell is counted down to", cells.AA.v_cutoff, "V", True,
             "The capacities above are to this voltage. A device that gives up higher gets less. " + _OURS),
    Constant("kb-awake", "Keyboard awake between keystrokes", KB_AWAKE_UA, "µA", True,
             "Key matrix scanned and the radio link kept up. The figure the keyboard's life is most sensitive to. " + _OURS),
    Constant("sleep", "Either device asleep", SLEEP_UA, "µA", True,
             "Waiting for a key or a movement. " + _OURS),
    Constant("q-key", "One keystroke", Q_KEY_UC, "µC", True,
             "Two radio packets of 1 ms at 6 mA, key down and key up. " + _OURS),
    Constant("mouse-move", "Mouse moving, at its 3 V rail", MOUSE_MOVE_UA, "µA", True,
             "Optical sensor tracking and the radio reporting. " + _OURS),
    Constant("mouse-idle", "Mouse awake and still, at its 3 V rail", MOUSE_IDLE_UA, "µA", True,
             "Sensor in its rest mode, link kept up. " + _OURS),
    Constant("rail", "Mouse electronics rail", RAIL_V, "V", True,
             "One 1.5 V cell cannot run a sensor directly, so the twin assumes a boost converter to 3 V. Dell does not describe the circuit. " + _OURS),
    Constant("boost-eta", "Boost converter efficiency", BOOST_ETA, "", True,
             "Cell to rail. With the cell taken at its nominal 1.5 V, the cell gives up 2.35 mAh for each one the rail uses. " + _OURS),
    Constant("awake-h", "Hours awake on a working day", AWAKE_H, "h", True,
             "The default desk. Dell does not state its usage model. " + _OURS),
    Constant("keystrokes", "Keystrokes on a working day", KEYSTROKES, "", True,
             "The default desk. " + _OURS),
    Constant("move-h", "Mouse movement on a working day", MOVE_H, "h", True,
             "The default desk: time the mouse is actually moving, not time in the hand. " + _OURS),
    Constant("active-days", "Working days in a week", ACTIVE_DAYS, "days", True,
             "The other days are spent asleep. " + _OURS),
    Constant("days-per-month", "Days in a month", DAYS_PER_MONTH, "days", False,
             "A definition: 365.25 / 12, rounded to two places."),
)
