"""A supercapacitor cell behind a boost converter, as closed forms.

Pure: no FastAPI, no IO, no clock, no randomness. Everything the trace, the
claims page and the drawing show about volts, joules, days and seconds is
computed here.

Whose numbers these are. Two kinds, and every entry in :data:`CONSTANTS`
says which it is:

* ``estimated=False``: on Dell's US product page for the Dell Pro 7
  Rechargeable Compact Keyboard and Mouse (KM746), fetched on 2026-12-18
  (``PRODUCT_PAGE``), or a definition (USB's default 5 V).
* ``estimated=True``: the twin's own. Dell publishes no capacitance, no
  voltage window, no leakage and no power draw for either device on that
  page, and the User's Guide could not be read (Dell's support pages
  refused this build's request with HTTP 403).

The physics. A capacitor of ``C`` farads at ``V`` volts holds ``C V^2 / 2``
joules. Its voltage falls the whole way down as it empties, so the
electronics run from a boost converter, which stops at a cut-off voltage
well above zero. The cell also leaks on its own, modelled as one resistor
across it. With a constant power ``P`` drawn from the cell and leakage
``V^2 / R``, writing ``u = V^2``::

    (C / 2) du/dt = -P - u / R
    u(t) = (u0 + P R) exp(-2 t / (R C)) - P R

which gives the run time, the energy leaked and the load that fits a run
time in closed form. A single resistor understates how fast a real cell
falls in its first days (charge redistribution); the drawer step that leans
on it is labelled illustrative wherever it is shown.

Charging is modelled two ways, because Dell's table gives the keyboard a
charging current (700 to 820 mA) without saying where it is measured:

* constant current into the cell (``turbo_j``, ``time_to_cutoff_s``,
  ``time_to_full_s``), the reading in which 820 mA is the cell's current;
* constant power into the cell under a current limit (``charge``,
  ``charge_time_s``), the reading in which 820 mA is drawn from the 5 V
  port and a converter delivers the same power at the cell's lower voltage.

The trace uses the second. Both are shown side by side on the claims page.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/keyboardsmice/apd/dell-pro-7-rechargeable-compact-keyboard-and-mouse-km746-us-english/f05j2/-"  # noqa: E501 (one literal, so the sources scan sees the whole address)
READ_ON = "2026-12-18"

_PAGE = f"Dell US product page, KM746, read {READ_ON}"
_OURS = "The twin's estimate. Dell publishes no figure on a page this build could read."

SECONDS_PER_DAY = 86_400.0

# --- Dell's figures (read) -------------------------------------------------

#: Dell: "The keyboard lasts up to 3 months" and "Maximum Battery Run Time
#: Keyboard/Keypad 3 Month". Read as 90 days by the twin.
KEYBOARD_CLAIM_DAYS = 90.0
#: Dell's marketing copy: "the mouse lasts 1.5 months on a full charge".
MOUSE_COPY_DAYS = 45.0
#: Dell's spec table, same page: "Maximum Battery Run Time Pointing Device 2 Month".
MOUSE_TABLE_DAYS = 60.0
#: Dell: "Turbo charge in just five seconds for a full day's use."
TURBO_SECONDS = 5.0
#: Dell's spec table: "Keyboard/Keypad Minimum Charging Current 700 mA".
KEYBOARD_CHARGE_A_MIN = 0.70
#: Dell's spec table: "Keyboard/Keypad Maximum Charging Current 820 mA".
KEYBOARD_CHARGE_A_MAX = 0.82
#: Dell's spec table: "Pointing Device Minimum Charging Current 500 mA".
MOUSE_CHARGE_A_MIN = 0.50
#: Dell's spec table: "Pointing Device Maximum Charging Power 11 W". The same
#: page's Additional Information block reads "tbd in P3" for the same row.
MOUSE_CHARGE_W_MAX = 11.0
#: USB's default bus voltage. A definition, not Dell's figure: the page says
#: only that the charging interface is USB Type-C.
USB_V = 5.0

# --- the twin's estimates --------------------------------------------------

#: Full-charge voltage of a single electric double-layer cell.
V_MAX = 2.7
#: Voltage at which the boost converter stops and the keyboard turns off.
V_CUT = 1.0
#: Boost converter efficiency, cell to electronics.
BOOST_ETA = 0.85
#: Keyboard draw while typing with the radio link up, watts.
ACTIVE_W = 0.6e-3
#: Keyboard draw asleep, watts.
SLEEP_W = 30e-6
#: Share of a working day spent typing, hours in a working day, working days
#: in a week.
TYPING_SHARE_OF_WORKDAY = 0.25
WORKDAY_HOURS = 8.0
WORKDAYS_PER_WEEK = 5.0
#: Leakage current at full voltage, amperes, modelled as one resistor.
LEAK_A_AT_FULL = 10e-6
#: Charger efficiency, USB port to cell, under the port-current reading.
CHARGER_ETA = 0.85
#: The mouse's average draw, a low and a high estimate, watts.
MOUSE_LOAD_LOW_W = 0.25e-3
MOUSE_LOAD_HIGH_W = 0.40e-3
#: A hybrid (lithium-ion) capacitor's window, for the what-if row only.
HYBRID_V_MAX = 3.8
HYBRID_V_CUT = 2.2


@dataclass(frozen=True)
class Constant:
    """One figure the model uses, with whose it is."""

    id: str
    label: str
    value: float
    unit: str
    estimated: bool
    reason: str


def typing_share() -> float:
    """Share of all hours in which the keyboard is being typed on."""
    return TYPING_SHARE_OF_WORKDAY * (WORKDAY_HOURS / 24.0) * (WORKDAYS_PER_WEEK / 7.0)


def average_load_w(active_w: float = ACTIVE_W, sleep_w: float = SLEEP_W,
                   share: Optional[float] = None) -> float:
    """Average draw at the electronics, watts."""
    f = typing_share() if share is None else share
    if not 0.0 <= f <= 1.0:
        raise ValueError("share must be between 0 and 1")
    return active_w * f + sleep_w * (1.0 - f)


def leak_resistance_ohm(leak_a: float = LEAK_A_AT_FULL, v_full: float = V_MAX) -> float:
    """The one resistor that passes ``leak_a`` at ``v_full``."""
    if leak_a <= 0:
        raise ValueError("leak current must be positive; pass r_leak=None for no leakage")
    return v_full / leak_a


def stored_j(c_f: float, v: float) -> float:
    """Energy in the cell, C V^2 / 2."""
    return 0.5 * c_f * v * v


def usable_j(c_f: float, vmax: float = V_MAX, vmin: float = V_CUT) -> float:
    """Energy between ``vmax`` and the cut-off ``vmin``; zero below the cut-off."""
    if vmax <= vmin:
        return 0.0
    return 0.5 * c_f * (vmax * vmax - vmin * vmin)


def stranded_j(c_f: float, v: float, vmin: float = V_CUT) -> float:
    """Energy in the cell that the electronics cannot reach: what lies below
    the cut-off."""
    return stored_j(c_f, min(v, vmin))


def _check(c_f: float, load_w: float, eta: float) -> float:
    if c_f <= 0:
        raise ValueError("capacitance must be positive")
    if load_w < 0:
        raise ValueError("load cannot be negative")
    if not 0 < eta <= 1:
        raise ValueError("efficiency must be in (0, 1]")
    return load_w / eta


def voltage_after(c_f: float, v0: float, seconds: float, load_w: float,
                  eta: float = BOOST_ETA, r_leak: Optional[float] = None) -> float:
    """Cell voltage after ``seconds`` of a constant load and leakage. The
    load is assumed to keep drawing; the caller stops at the cut-off."""
    p = _check(c_f, load_w, eta)
    if seconds < 0:
        raise ValueError("seconds cannot be negative")
    u0 = v0 * v0
    if r_leak is None:
        u = u0 - 2.0 * p * seconds / c_f
    else:
        pr = p * r_leak
        u = (u0 + pr) * math.exp(-2.0 * seconds / (r_leak * c_f)) - pr
    return math.sqrt(u) if u > 0 else 0.0


def runtime_s(c_f: float, load_w: float, eta: float = BOOST_ETA,
              r_leak: Optional[float] = None, v0: float = V_MAX,
              vmin: float = V_CUT) -> float:
    """Seconds from ``v0`` down to the cut-off under a constant load."""
    p = _check(c_f, load_w, eta)
    if v0 <= vmin:
        return 0.0
    u0, uc = v0 * v0, vmin * vmin
    if r_leak is None:
        if p == 0:
            return math.inf
        return 0.5 * c_f * (u0 - uc) / p
    pr = p * r_leak
    return 0.5 * r_leak * c_f * math.log((u0 + pr) / (uc + pr))


def runtime_days(c_f: float, load_w: float, eta: float = BOOST_ETA,
                 r_leak: Optional[float] = None, v0: float = V_MAX,
                 vmin: float = V_CUT) -> float:
    return runtime_s(c_f, load_w, eta, r_leak, v0, vmin) / SECONDS_PER_DAY


def leaked_j(c_f: float, v0: float, seconds: float, load_w: float,
             eta: float = BOOST_ETA, r_leak: Optional[float] = None) -> float:
    """Joules lost through the leakage resistor over ``seconds``: the
    integral of V^2 / R along the closed-form voltage."""
    p = _check(c_f, load_w, eta)
    if r_leak is None:
        return 0.0
    pr = p * r_leak
    decay = 1.0 - math.exp(-2.0 * seconds / (r_leak * c_f))
    return 0.5 * c_f * (v0 * v0 + pr) * decay - p * seconds


def fit_capacitance(target_days: float, load_w: float, eta: float = BOOST_ETA,
                    r_leak: Optional[float] = None, vmax: float = V_MAX,
                    vmin: float = V_CUT) -> float:
    """The capacitance that runs exactly ``target_days``. With a fixed
    leakage resistor the run time is linear in C, so one division does it."""
    if target_days <= 0:
        raise ValueError("target must be positive")
    per_farad = runtime_days(1.0, load_w, eta, r_leak, vmax, vmin)
    return target_days / per_farad


def load_for_runtime_w(c_f: float, target_days: float, eta: float = BOOST_ETA,
                       r_leak: Optional[float] = None, vmax: float = V_MAX,
                       vmin: float = V_CUT) -> float:
    """The average draw at the electronics that empties the cell in exactly
    ``target_days``. Zero if leakage alone empties it sooner."""
    t = target_days * SECONDS_PER_DAY
    u0, uc = vmax * vmax, vmin * vmin
    if r_leak is None:
        return eta * 0.5 * c_f * (u0 - uc) / t
    k = math.exp(2.0 * t / (r_leak * c_f))
    pr = (u0 - k * uc) / (k - 1.0)
    return max(0.0, eta * pr / r_leak)


# --- charging at constant current into the cell ----------------------------


def turbo_j(c_f: float, v0: float, i_a: float, seconds: float = TURBO_SECONDS,
            vmin: float = V_CUT, vmax: float = V_MAX) -> float:
    """Usable joules added by ``seconds`` at a constant ``i_a`` into the
    cell. Charge that only lifts the cell toward the cut-off adds none."""
    if i_a < 0 or seconds < 0:
        raise ValueError("current and time cannot be negative")
    v1 = min(vmax, v0 + i_a * seconds / c_f)
    hi, lo = max(v1, vmin), max(v0, vmin)
    return 0.5 * c_f * (hi * hi - lo * lo)


def time_to_cutoff_s(c_f: float, v0: float, vmin: float = V_CUT,
                     i_a: float = 2.0) -> float:
    """Seconds of constant-current charge before the cell reaches the
    cut-off and the first usable joule arrives."""
    if i_a <= 0:
        raise ValueError("current must be positive")
    return max(0.0, c_f * (vmin - v0) / i_a)


def time_to_full_s(c_f: float, v0: float, i_a: float, vmax: float = V_MAX) -> float:
    """Seconds to full at constant current, ignoring the taper near full."""
    if i_a <= 0:
        raise ValueError("current must be positive")
    return max(0.0, c_f * (vmax - v0) / i_a)


def current_for_turbo_a(c_f: float, joules: float, seconds: float = TURBO_SECONDS,
                        vmin: float = V_CUT) -> float:
    """The constant current that adds ``joules`` in ``seconds`` from the cut-off."""
    v1 = math.sqrt(vmin * vmin + 2.0 * joules / c_f)
    return (v1 - vmin) * c_f / seconds


# --- charging at constant power under a current limit ----------------------


def charger_cell_w(port_a: float = KEYBOARD_CHARGE_A_MAX, usb_v: float = USB_V,
                   eta: float = CHARGER_ETA) -> float:
    """Power into the cell if ``port_a`` is drawn from the USB port."""
    return usb_v * port_a * eta


def charge(c_f: float, v0: float, seconds: float, p_w: float, i_max_a: float,
           vmax: float = V_MAX) -> float:
    """Cell voltage after ``seconds`` on a charger that delivers ``p_w`` into
    the cell but no more than ``i_max_a``. Below ``p_w / i_max_a`` volts the
    current limit rules and the voltage climbs in a straight line; above it
    the power limit rules and V^2 climbs in a straight line."""
    if p_w <= 0 or i_max_a <= 0:
        raise ValueError("charger power and current limit must be positive")
    if seconds < 0:
        raise ValueError("seconds cannot be negative")
    knee = p_w / i_max_a
    v, left = v0, seconds
    if v < knee:
        t_cc = c_f * (knee - v) / i_max_a
        if left <= t_cc:
            return min(vmax, v + i_max_a * left / c_f)
        v, left = knee, left - t_cc
    return min(vmax, math.sqrt(v * v + 2.0 * p_w * left / c_f))


def charge_time_s(c_f: float, v0: float, v_target: float, p_w: float,
                  i_max_a: float) -> float:
    """Seconds on the same charger from ``v0`` up to ``v_target``."""
    if p_w <= 0 or i_max_a <= 0:
        raise ValueError("charger power and current limit must be positive")
    if v_target <= v0:
        return 0.0
    knee = p_w / i_max_a
    t = 0.0
    v = v0
    if v < knee:
        top = min(knee, v_target)
        t += c_f * (top - v) / i_max_a
        v = top
    if v_target > v:
        t += 0.5 * c_f * (v_target * v_target - v * v) / p_w
    return t


def usable_added_j(c_f: float, v0: float, v1: float, vmin: float = V_CUT) -> float:
    """Usable joules gained going from ``v0`` to ``v1``."""
    hi, lo = max(v1, vmin), max(v0, vmin)
    return 0.5 * c_f * (hi * hi - lo * lo)


# --- the fitted cell ---------------------------------------------------------


def keyboard_cell_f() -> float:
    """The capacitance Dell's three months implies under the twin's
    estimates. Not a measured value."""
    return fit_capacitance(KEYBOARD_CLAIM_DAYS, average_load_w(), BOOST_ETA,
                           leak_resistance_ohm())


def charger_current_limit_a(p_w: Optional[float] = None, vmin: float = V_CUT) -> float:
    """The twin's assumed current limit: the current the charger supplies at
    the cut-off, so that it is power-limited from the cut-off up."""
    return (charger_cell_w() if p_w is None else p_w) / vmin


CONSTANTS: list[Constant] = [
    Constant("keyboard-days", "Keyboard run time, up to", KEYBOARD_CLAIM_DAYS, "days",
             False, _PAGE + ' ("up to 3 months"; 90 days is the twin\'s reading of three months)'),
    Constant("mouse-days-copy", "Mouse run time, marketing copy", MOUSE_COPY_DAYS, "days",
             False, _PAGE + ' ("the mouse lasts 1.5 months on a full charge")'),
    Constant("mouse-days-table", "Mouse run time, spec table", MOUSE_TABLE_DAYS, "days",
             False, _PAGE + ' ("Maximum Battery Run Time Pointing Device 2 Month")'),
    Constant("turbo-seconds", "Turbo charge", TURBO_SECONDS, "s",
             False, _PAGE + ' ("Turbo charge in just five seconds for a full day\'s use")'),
    Constant("keyboard-charge-min", "Keyboard charging current, minimum", KEYBOARD_CHARGE_A_MIN, "A",
             False, _PAGE + " (spec table; the page does not say where it is measured)"),
    Constant("keyboard-charge-max", "Keyboard charging current, maximum", KEYBOARD_CHARGE_A_MAX, "A",
             False, _PAGE + " (spec table; the page does not say where it is measured)"),
    Constant("mouse-charge-min", "Mouse charging current, minimum", MOUSE_CHARGE_A_MIN, "A",
             False, _PAGE + " (spec table)"),
    Constant("mouse-charge-power", "Mouse charging power, maximum", MOUSE_CHARGE_W_MAX, "W",
             False, _PAGE + ' (spec table; the same page also prints "tbd in P3" for this row)'),
    Constant("usb-volts", "USB bus voltage", USB_V, "V",
             False, "USB's default bus voltage, a definition. Dell states only that the charging interface is USB Type-C."),
    Constant("v-max", "Cell voltage, full", V_MAX, "V", True,
             _OURS + " 2.7 V is a common rating for a single double-layer cell."),
    Constant("v-cut", "Cell voltage, cut-off", V_CUT, "V", True,
             _OURS + " A boost converter needs some input voltage to run; 1.0 V is assumed."),
    Constant("boost-eta", "Boost converter efficiency", BOOST_ETA, "", True, _OURS),
    Constant("active-w", "Keyboard draw while typing", ACTIVE_W, "W", True, _OURS),
    Constant("sleep-w", "Keyboard draw asleep", SLEEP_W, "W", True, _OURS),
    Constant("typing-share", "Share of all hours spent typing", typing_share(), "", True,
             _OURS + " A quarter of an 8-hour day, five days a week."),
    Constant("leak-a", "Leakage current at full voltage", LEAK_A_AT_FULL, "A", True,
             _OURS + " One resistor; a real cell loses charge faster in its first days."),
    Constant("charger-eta", "Charger efficiency, port to cell", CHARGER_ETA, "", True, _OURS),
    Constant("mouse-load-low", "Mouse average draw, low", MOUSE_LOAD_LOW_W, "W", True, _OURS),
    Constant("mouse-load-high", "Mouse average draw, high", MOUSE_LOAD_HIGH_W, "W", True, _OURS),
    Constant("hybrid-v-max", "Hybrid capacitor voltage, full (what-if)", HYBRID_V_MAX, "V", True,
             _OURS + " Dell says supercapacitor and no more; a lithium-ion capacitor is one thing that word can cover."),
    Constant("hybrid-v-cut", "Hybrid capacitor voltage, cut-off (what-if)", HYBRID_V_CUT, "V", True, _OURS),
]
