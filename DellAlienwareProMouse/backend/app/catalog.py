"""Catalog for the Alienware Pro Wireless Gaming Mouse twin: backend data,
not frontend code. Categories map onto the map via ``region_ids`` so the UI
can light up where an entry lives. The mouse is one fixed product, so the
entries are not things you order: they are the settings it has, what Dell
states about each part, what the twin works out, and a last category that
keeps the two apart. Every figure is Dell's, from the product page read on
2026-12-19, unless the entry says it is the twin's."""

from __future__ import annotations

from . import mouse
from .anatomy import PRICE
from .leveling import L
from .models import CatalogCategory, CatalogOption

_UPPER = mouse.capacity_bounds(1.0)
_LIKELY = mouse.capacity_bounds(mouse.CHARGE_ETA)
_H8 = f"{mouse.runtime_h(8000):.0f}"
_H2 = f"{mouse.runtime_h(2000):.0f}"
_REPORTS = f"{100 * mouse.power_line()[1]:.1f}"
_FLOOR = f"{mouse.min_rate_no_clip(mouse.MAX_SPEED_IPS, mouse.MAX_DPI):.0f}"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="report-rate",
        name="Report rate: the setting this twin is about",
        blurb=(
            "Dell's table lists three polling rates, 1 kHz, 4 kHz and 8 kHz, "
            "set in Alienware Command Center. The first two work over the "
            "radio; 8 kHz needs the cable."
        ),
        limits="4 kHz wireless, 8 kHz wired (Dell)",
        region_ids=["controller", "radio", "usb-c", "interval"],
        options=[
            CatalogOption(
                id="rate-1khz",
                name="1 kHz, wireless",
                summary="One report a millisecond; Dell: 120 hours.",
                details=L(
                    novice=(
                        "At this setting the mouse sends 1,000 reports a "
                        "second, one every millisecond. A click waits for "
                        "the next report, half a millisecond on average and "
                        "a full millisecond at most. Dell says the battery "
                        "lasts up to 120 hours here. It is the setting every "
                        "other one on this twin is compared with."
                    ),
                    standard=(
                        "1,000 reports a second: an average wait of 0.5 ms, "
                        "a worst case of 1 ms, and Dell's 120 hours. The "
                        "baseline for every comparison in the twin."
                    ),
                    expert="1 kHz: 0.5 ms mean, 1 ms worst, 120 h (Dell).",
                ),
            ),
            CatalogOption(
                id="rate-4khz",
                name="4 kHz, wireless",
                summary="Dell: \"4KHz wireless - 0.25ms response times\", 32 hours.",
                details=L(
                    novice=(
                        "At this setting the mouse sends 4,000 reports a "
                        "second, one every quarter of a millisecond. Dell "
                        "calls that quarter millisecond the response time. "
                        "It is the longest a click can wait; a typical "
                        "click waits half of it, an eighth of a "
                        "millisecond. Compared with 1 kHz that saves three "
                        "eighths of a millisecond, and Dell's battery "
                        "figure drops from 120 hours to 32."
                    ),
                    standard=(
                        "4,000 reports a second: an interval of 0.25 ms, "
                        "which is the figure Dell quotes, and an average "
                        "wait of 0.125 ms. Against 1 kHz it saves 0.375 ms "
                        "on average for 3.75 times the drain: Dell's 32 "
                        "hours against 120."
                    ),
                    expert="4 kHz: 0.125 ms mean, 0.25 ms worst (Dell's figure), 32 h (Dell).",
                ),
            ),
            CatalogOption(
                id="rate-8khz-wired",
                name="8 kHz, on the cable",
                summary="Dell: \"8KHz wired - 0.125ms response times\".",
                details=L(
                    novice=(
                        "With the cable plugged in the mouse can send 8,000 "
                        "reports a second. Dell's 0.125 milliseconds is the "
                        "gap between reports; a typical click waits half of "
                        "it. Dell does not offer this setting over the "
                        "radio and does not say why. On this twin's "
                        "straight-line estimate the battery would last "
                        f"about {_H8} hours at this rate, which would be "
                        "one reason. That is a guess, not Dell's statement."
                    ),
                    standard=(
                        "8,000 reports a second on the cable: an interval "
                        "of 0.125 ms, Dell's figure, and an average wait of "
                        "0.0625 ms. Dell gives no reason for wired only. "
                        f"The twin's line gives about {_H8} hours on the "
                        "cell at this rate, an inference that fits."
                    ),
                    expert=f"8 kHz wired: 0.0625 ms mean. About {_H8} h on the cell (inference).",
                ),
            ),
            CatalogOption(
                id="rate-others",
                name="125 Hz, 500 Hz and 2 kHz",
                summary="Not on Dell's page; drawn by the twin to show the line.",
                details=(
                    "Dell's table lists only 1, 4 and 8 kHz. The twin also "
                    "plays 125 Hz, 500 Hz and 2 kHz so that the line through "
                    "Dell's two run times can be seen between and beyond "
                    f"them (about {_H2} hours at 2 kHz) and so that the "
                    "report-width floor near 516 Hz has a rate on each side. "
                    "Whether the mouse can be set to these rates was not "
                    "read from Dell."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery: two figures and a fast charge",
        blurb=(
            "Dell states a lithium ion polymer battery, two run times, a "
            "fast-charge figure and a charging power, and no capacity on the "
            "page read."
        ),
        limits="Up to 32 hours at 4 kHz or 120 hours at 1 kHz (Dell)",
        region_ids=["cell", "usb-c"],
        options=[
            CatalogOption(
                id="two-run-times",
                name="32 hours and 120 hours",
                summary="Dell: \"Up to 32hrs at 4KHz or 120hrs at 1KHz\".",
                details=L(
                    novice=(
                        "These are the only two battery figures Dell gives, "
                        "and they are enough to learn something. Four times "
                        "the reports drains the battery 3.75 times as fast, "
                        "which is very nearly four times. So almost all of "
                        "the battery's energy must be going on sending "
                        f"reports: {_REPORTS}% of it at 1 kHz, if the drain "
                        "is a fixed part plus a part per report. Dell does "
                        "not say how the two figures were measured."
                    ),
                    standard=(
                        "Four times the rate for 3.75 times the drain. As a "
                        "fixed draw plus an energy per report, the ratio "
                        f"alone puts {_REPORTS}% of the 1 kHz drain on "
                        "reports. The page read does not state the test "
                        "conditions for either figure."
                    ),
                    expert=f"120/32 = 3.75; {_REPORTS}% of the 1 kHz drain is reports on a linear model.",
                ),
            ),
            CatalogOption(
                id="fast-charge",
                name="Five minutes for six hours",
                summary="Dell: \"5-minute charge for 6hrs of 1KHz gameplay\".",
                details=(
                    "Dell's table gives 1.50 W as both the minimum and the "
                    "maximum charging power and lists no charger in the box. "
                    "Five minutes at 1.50 W is at most "
                    f"{_UPPER.charge_wh:.3f} Wh. Spread over Dell's six "
                    f"hours that is at most {_UPPER.draw_1khz_mw:.1f} mW at "
                    "1 kHz, which is the only route on the page to the "
                    "mouse's power draw."
                ),
            ),
            CatalogOption(
                id="capacity",
                name="Capacity: not stated, bounded",
                summary=f"At most {_UPPER.capacity_wh:.1f} Wh by the twin's arithmetic.",
                details=(
                    "Dell's page gives the chemistry, lithium ion polymer, "
                    "and no capacity. From the fast-charge sentence the "
                    f"cell is at most {_UPPER.capacity_wh:.1f} Wh if all of "
                    "the 1.50 W reaches it, and about "
                    f"{_LIKELY.capacity_wh:.1f} Wh if "
                    f"{100 * mouse.CHARGE_ETA:.0f}% does, which is the "
                    "twin's estimate. Neither is Dell's figure, and no run "
                    "time on the twin depends on them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sensor",
        name="Sensor: resolution, speed and the report's width",
        blurb=(
            "Dell states the sensor's ceilings. Whether one report can carry "
            "a flick at both ceilings depends on the report format, which "
            "Dell does not publish."
        ),
        limits="26,000 DPI, 650 in/s, 50 g (Dell)",
        region_ids=["sensor", "controller"],
        options=[
            CatalogOption(
                id="sensor-ceilings",
                name="26,000 DPI at 650 inches a second",
                summary="Dell: \"up to 50g acceleration ... up to 26k DPI, and 650 IPS\".",
                details=(
                    "Both ceilings at once would be 16.9 million counts a "
                    "second. Nobody plays there: at 26,000 DPI one inch of "
                    "hand movement is 26,000 counts. The figure matters as "
                    "the worst case a report has to carry."
                ),
            ),
            CatalogOption(
                id="report-width",
                name="A 16-bit report, if that is what it is",
                summary=f"Assumed by the twin; would clip under about {_FLOOR} Hz at both ceilings.",
                details=L(
                    novice=(
                        "Each report has a fixed amount of room for the "
                        "movement count. Dell does not say how much. Many "
                        "gaming mice use 16 bits for each direction, which "
                        "can hold a count up to 32,767, and this twin "
                        "assumes the same. On that assumption the mouse "
                        f"needs at least {_FLOOR} reports a second to carry "
                        "the fastest flick at the highest resolution. At "
                        "1 kHz and above it always fits."
                    ),
                    standard=(
                        "A signed 16-bit axis holds 32,767 counts. At "
                        "Dell's two ceilings that needs at least "
                        f"{_FLOOR} Hz; every rate Dell lists clears it. The "
                        "width is the twin's assumption: Dell publishes no "
                        "report format."
                    ),
                    expert=f"16.9 M counts/s over 32,767 = {_FLOOR} Hz floor. 16-bit assumed.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="buttons",
        name="Buttons: optical switches",
        blurb=(
            "Dell describes optical switches under what it calls "
            "Magnetic-Force Keyplates, six programmable buttons and a "
            "durability figure."
        ),
        limits="Up to 70 million clicks (Dell); no debounce figure",
        region_ids=["switch"],
        options=[
            CatalogOption(
                id="optical-switches",
                name="Optical switches under Magnetic-Force Keyplates",
                summary="Dell: \"faster button debounce times\", no figure.",
                details=(
                    "An optical switch reads a beam of light being cut "
                    "rather than two contacts closing, so there is no "
                    "contact bounce for firmware to wait out. Dell says the "
                    "keyplates prevent stuck buttons when clicking rapidly. "
                    "It gives no debounce time, so the twin's clock adds "
                    "nothing at the switch."
                ),
            ),
            CatalogOption(
                id="six-buttons",
                name="Six programmable buttons",
                summary="Including a profile switch button (Dell).",
                details=(
                    "Dell's table lists six programmable buttons and a "
                    "vertical scroll wheel, and the page describes a "
                    "dedicated profile switch button set through Alienware "
                    "Command Center."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="The way out: dongle or cable",
        blurb=(
            "Dell lists 2.4 GHz wireless through a USB Type-C receiver and "
            "a detachable 2 m cable. The page does not mention Bluetooth."
        ),
        limits="2.40 GHz or USB Type-C (Dell)",
        region_ids=["radio", "dongle", "usb-c", "cable", "host"],
        options=[
            CatalogOption(
                id="dongle",
                name="USB-C dongle, stored in the mouse",
                summary="Dell: \"built-in dongle housing recess\".",
                details=(
                    "The receiver plugs into a USB Type-C port and stores "
                    "in a recess in the mouse for travel. Dell publishes no "
                    "latency for the radio link or the dongle, so the twin "
                    "counts none."
                ),
            ),
            CatalogOption(
                id="cable",
                name="2 m braided cable",
                summary="Charges the mouse and carries 8 kHz (Dell).",
                details=(
                    "Dell lists a 2 m, 6.56 ft, light and ultra-flexible "
                    "braided cable, detachable. Plugged in, it powers the "
                    "mouse, charges the cell and allows the 8 kHz setting."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="whose-number",
        name="Whose number is it",
        blurb=(
            "The twin mixes three kinds of figure and labels each: what "
            "Dell's page states, what follows from it by arithmetic, and "
            "what the twin assumes."
        ),
        limits=f"Dell Price {PRICE}, read {mouse.READ_ON}",
        region_ids=[],
        options=[
            CatalogOption(
                id="dells",
                name="Dell's",
                summary="Read from the US product page.",
                details=(
                    "The three report rates and which is wired only, the "
                    "two run times, the fast charge, 1.50 W, the 0.25 ms "
                    "and 0.125 ms response times, 26,000 DPI, 650 in/s, "
                    "50 g, the optical switches, 70 million clicks, the "
                    "weight, the 2-year warranty and the price."
                ),
            ),
            CatalogOption(
                id="arithmetic",
                name="Arithmetic on Dell's figures",
                summary="The average wait, the drain ratio, the capacity bound.",
                details=(
                    "The average wait is half the interval by definition. "
                    "The 3.75 drain ratio is 120 over 32. The 2.5 Wh bound "
                    "is five minutes at 1.50 W, over six hours, times 120 "
                    "hours. None of these needs an assumption beyond "
                    "Dell's own sentences being true together."
                ),
            ),
            CatalogOption(
                id="twins",
                name="The twin's",
                summary="The straight line, the extra rates, the 16-bit report.",
                details=(
                    "The straight line through the two run times and every "
                    "run time read off it, the rates 125 Hz, 500 Hz and 2 "
                    "kHz, the 16-bit report width, the 85% charging "
                    "efficiency, and the reading that 8 kHz is wired only "
                    "because of the run time. The comparison with Reflex "
                    "uses the NvidiaReflex twin's illustrative machine."
                ),
            ),
        ],
    ),
]
