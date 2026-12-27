"""The Alienware Pro Wireless Gaming Mouse as arithmetic: what Dell states,
and what follows from it.

Pure: no IO, no clock, no randomness. Everything Dell states is in ``DELL``
with the words it was read in; everything else is derived here or is an
estimate named in ``CONSTANTS``.

Three questions, each answered from Dell's own figures.

**What does a faster report rate buy?** A press waits for the next report:
half an interval on average, a whole one at worst (``twinkit.reportrate``).
Dell's "0.25ms response times" at 4 kHz is the whole interval.

**What does it cost?** Dell gives two run times, 32 hours at 4 kHz and 120
hours at 1 kHz. Read as two points on a straight line in report rate,

    P(f) = a + b * f        a: drawn whatever the rate, b: joules per report

their ratio fixes ``a / b`` with no knowledge of the cell, and so fixes the
run time at every other rate relative to Dell's 120 hours. The line is the
twin's reading; Dell states two points and no model.

**Can the report carry the motion?** At a hand speed and a resolution the
sensor produces ``speed * dpi`` counts a second, and each report carries the
counts since the last one. If the per-axis field is a signed 16-bit number
(an assumption; Dell publishes no report format) it holds 32,767.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.reportrate import avg_wait_ms, interval_ms, worst_wait_ms

#: Dell's US product page, and the day it was read for this twin.
PRODUCT_PAGE = "https://www.dell.com/en-us/shop/mice/apd/alienware-pro-wireless-gaming-mouse/584rn/-"
READ_ON = "2026-12-19"


class DellFact(NamedTuple):
    """One thing Dell's page states, in Dell's words."""

    id: str
    label: str
    text: str


#: Read from ``PRODUCT_PAGE`` on ``READ_ON`` (``sources.json``).
DELL: tuple[DellFact, ...] = (
    DellFact("price", "Dell Price, US", "$109.99"),
    DellFact("rates", "Polling Rate (specification table)", "1 kHz, 4 kHz, 8 kHz"),
    DellFact("headline", "Page title", "4KHz Wireless & 8KHz Wired"),
    DellFact("battery", "Battery life", "Up to 32hrs at 4KHz or 120hrs at 1KHz. 5-minute charge for 6hrs of 1KHz gameplay"),
    DellFact("response-wireless", "Response time, wireless", "4KHz wireless - 0.25ms response times"),
    DellFact("response-wired", "Response time, wired", "8KHz wired - 0.125ms response times"),
    DellFact("chemistry", "Battery Chemistry", "Lithium Ion (Li-Ion) Polymer"),
    DellFact("charging", "Minimum and Maximum Charging Power", "1.50 W"),
    DellFact("charger", "Charger Included", "No"),
    DellFact("dpi", "Movement Resolution (dpi)", "26000"),
    DellFact("speed", "Mouse Tracking Speed", "650 in/s"),
    DellFact("acceleration", "Maximum Acceleration", "50 Gs"),
    DellFact("weight", "Weight", "2.08 oz; 0.13 lb (<60 g)"),
    DellFact("switches", "Switches", "Magnetic-Force Keyplates with optical switches"),
    DellFact("clicks", "Click durability", "up to 70 million clicks"),
    DellFact("wireless", "Wireless Operating Frequency", "2.40 GHz"),
    DellFact("receiver", "Wireless Receiver Interface", "USB Type C"),
    DellFact("cable", "Cable", "2m Light Ultra-flexible Braided Cable"),
    DellFact("buttons", "Number of Programmable Buttons", "6"),
    DellFact("size", "Height, width, length", "1.60 in, 2.50 in, 4.90 in"),
    DellFact("recycled", "Post-consumer recycled plastic", "82%"),
    DellFact("warranty", "Limited Warranty", "2 Year"),
)

# --- Dell's figures, as numbers ----------------------------------------------

#: The two run times Dell states, hours, and the rates they are stated at.
BASE_RATE_HZ = 1000
BASE_RUNTIME_H = 120.0
FAST_RATE_HZ = 4000
FAST_RUNTIME_H = 32.0
#: "5-minute charge for 6hrs of 1KHz gameplay", and the 1.50 W in the table.
FAST_CHARGE_MIN = 5.0
FAST_CHARGE_BUYS_H = 6.0
CHARGE_W = 1.50
#: The sensor's ceilings.
MAX_DPI = 26_000
MAX_SPEED_IPS = 650
#: The rates in Dell's specification table, and which of them it offers
#: without the cable ("4KHz wireless", "8KHz wired").
DELL_RATES_HZ = (1000, 4000, 8000)
MAX_WIRELESS_HZ = 4000
WIRED_ONLY_HZ = 8000
#: What Dell's page calls the response time at each headline rate, ms.
DELL_RESPONSE_MS = {4000: 0.25, 8000: 0.125}

# --- the twin's own ----------------------------------------------------------

#: The rates the twin draws. 125, 500 and 2,000 Hz are not on Dell's page;
#: they are there to show the line between and beyond Dell's two points.
RATES_HZ = (125, 500, 1000, 2000, 4000, 8000)
#: Width of one axis of motion in a report, bits, signed. An assumption:
#: Dell publishes no report format, and HID report descriptors vary.
REPORT_BITS = 16
#: Share of the charger's 1.50 W that ends up in the cell. An estimate.
CHARGE_ETA = 0.85
#: Nominal cell voltage used only to turn watt-hours into milliamp-hours.
#: The usual figure for a lithium-ion polymer cell; not from Dell.
CELL_NOMINAL_V = 3.7
#: What the NvidiaReflex twin's default trace saves end to end, ms: 40.0
#: without Reflex less 23.5 with it. Illustrative there; copied here and
#: held to that twin's engine text in tests/test_mouse.py.
REFLEX_SAVED_MS = 16.5


# --- the line ----------------------------------------------------------------


def runtime_ratio() -> float:
    """P(4 kHz) / P(1 kHz), from Dell's two run times alone."""
    return BASE_RUNTIME_H / FAST_RUNTIME_H


def fixed_per_report_hz() -> float:
    """``a / b``: the fixed draw expressed as the report rate that would cost
    the same. From ``a + f2*b = rho * (a + f1*b)``."""
    rho = runtime_ratio()
    return (FAST_RATE_HZ - rho * BASE_RATE_HZ) / (rho - 1.0)


def power_line() -> tuple[float, float]:
    """(fixed share, report share) of the drain at 1 kHz. They sum to 1."""
    a = fixed_per_report_hz()
    total = a + BASE_RATE_HZ
    return a / total, BASE_RATE_HZ / total


def fixed_drain() -> float:
    """The part of the drain no rate changes, in units of the 1 kHz drain."""
    return power_line()[0]


def report_drain(rate_hz: float) -> float:
    """The part that is reports, in units of the 1 kHz drain."""
    return power_line()[1] * rate_hz / BASE_RATE_HZ


def drain_relative(rate_hz: float) -> float:
    """Drain at ``rate_hz`` over the drain at 1 kHz."""
    a = fixed_per_report_hz()
    return (a + rate_hz) / (a + BASE_RATE_HZ)


def runtime_h(rate_hz: float) -> float:
    """Hours on a full cell at ``rate_hz``: Dell's 120 over the relative
    drain. Dell's own figure at 1 and 4 kHz; the line everywhere else."""
    return BASE_RUNTIME_H / drain_relative(rate_hz)


def runtime_is_dells(rate_hz: float) -> bool:
    return rate_hz in (BASE_RATE_HZ, FAST_RATE_HZ)


def offered_wireless(rate_hz: float) -> bool:
    """Dell offers up to 4 kHz without the cable and 8 kHz with it."""
    return rate_hz <= MAX_WIRELESS_HZ


def on_dells_page(rate_hz: float) -> bool:
    return rate_hz in DELL_RATES_HZ


# --- what a rate buys ----------------------------------------------------------


def wait_saved_ms(rate_hz: float) -> float:
    """Average wait removed against 1 kHz; negative below it."""
    return avg_wait_ms(BASE_RATE_HZ) - avg_wait_ms(rate_hz)


def hours_given_up(rate_hz: float) -> float:
    """Run time given up against 1 kHz; negative below it."""
    return BASE_RUNTIME_H - runtime_h(rate_hz)


def ms_bought_per_hour(rate_hz: float) -> float:
    """Average wait saved per hour of run time given up, against 1 kHz.
    0 at 1 kHz itself, where nothing is traded."""
    hours = hours_given_up(rate_hz)
    return 0.0 if hours == 0 else wait_saved_ms(rate_hz) / hours


def share_of_reflex(rate_hz: float) -> float:
    """The average wait saved against 1 kHz, as a share of what the Reflex
    twin's default trace saves."""
    return wait_saved_ms(rate_hz) / REFLEX_SAVED_MS


# --- the report's width --------------------------------------------------------


def counts_per_second(speed_ips: float, dpi: float) -> float:
    return speed_ips * dpi


def counts_per_report(rate_hz: float, speed_ips: float, dpi: float) -> float:
    """Counts the sensor adds on one axis between two reports."""
    return counts_per_second(speed_ips, dpi) / rate_hz


def report_field_max(bits: int = REPORT_BITS) -> int:
    """The largest count a signed field of ``bits`` bits can carry."""
    return 2 ** (bits - 1) - 1


def clips(rate_hz: float, speed_ips: float, dpi: float, bits: int = REPORT_BITS) -> bool:
    return counts_per_report(rate_hz, speed_ips, dpi) > report_field_max(bits)


def min_rate_no_clip(speed_ips: float, dpi: float, bits: int = REPORT_BITS) -> float:
    """The report rate below which one report cannot hold the motion."""
    return counts_per_second(speed_ips, dpi) / report_field_max(bits)


# --- the cell, bounded ---------------------------------------------------------


class Capacity(NamedTuple):
    """What the fast-charge sentence allows the cell to be, at one share of
    the charger's power reaching it."""

    eta: float
    charge_wh: float       # energy five minutes put in the cell
    draw_1khz_mw: float    # that energy over Dell's six hours
    capacity_wh: float     # that draw for Dell's 120 hours
    capacity_mah: float    # at CELL_NOMINAL_V
    fixed_mw: float        # a
    per_report_uj: float   # b


def capacity_bounds(eta: float = 1.0) -> Capacity:
    """``eta`` = 1 is the upper bound: every watt of Dell's 1.50 W reaches
    the cell. Dell does not say whether 1.50 W is measured at the port."""
    charge_wh = CHARGE_W * eta * FAST_CHARGE_MIN / 60.0
    draw_w = charge_wh / FAST_CHARGE_BUYS_H
    capacity_wh = draw_w * BASE_RUNTIME_H
    fixed, reports = power_line()
    return Capacity(
        eta=eta,
        charge_wh=charge_wh,
        draw_1khz_mw=draw_w * 1e3,
        capacity_wh=capacity_wh,
        capacity_mah=capacity_wh / CELL_NOMINAL_V * 1e3,
        fixed_mw=draw_w * fixed * 1e3,
        per_report_uj=draw_w * reports / BASE_RATE_HZ * 1e6,
    )


__all__ = [
    "avg_wait_ms", "interval_ms", "worst_wait_ms",
]
