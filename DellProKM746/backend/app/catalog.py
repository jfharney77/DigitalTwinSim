"""Catalog for the KM746 keyboard and mouse twin: backend data, not frontend
code. Categories map onto the map via ``region_ids`` so the UI can light up
where an entry lives. The KM746 is one fixed product, so the entries are not
things you order: they are what Dell states, what the twin estimates, and a
last category that keeps the two apart. Every figure is Dell's, from the
product page read on 2026-12-18, unless the entry says it is the twin's."""

from __future__ import annotations

from . import cell
from .anatomy import PRICE
from .engine import CHARGER_W, cell_figures, simulate
from .leveling import L
from .models import CatalogCategory, CatalogOption

_FIG = cell_figures()
_TRACE = simulate()
_CAP = f"{_FIG.capacitance_f:.0f}"
_USABLE = f"{_FIG.usable_full_j:.0f}"
_BELOW = f"{_FIG.below_cutoff_full_j:.0f}"
_WH = f"{_FIG.usable_full_wh:.2f}"
_NO_LEAK = f"{cell.runtime_days(_FIG.capacitance_f, _FIG.load_uw / 1e6, cell.BOOST_ETA, None):.0f}"
_LEAKED = f"{_TRACE[3].leaked_j:.0f}"
_TURBO_J = f"{_TRACE[4].step_usable_added_j:.1f}"
_TURBO_DAYS = f"{_TRACE[4].days_left:.1f}"
_FULL_MIN = f"{cell.charge_time_s(_FIG.capacitance_f, cell.V_CUT, cell.V_MAX, CHARGER_W, _FIG.charger_limit_a) / 60.0:.1f}"
_EMPTY_S = f"{cell.charge_time_s(_FIG.capacitance_f, 0.0, cell.V_CUT, CHARGER_W, _FIG.charger_limit_a):.0f}"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="cell",
        name="The cell: stored, usable, leaked",
        blurb=(
            "Dell states a rechargeable supercapacitor and gives no figures "
            "for it. The numbers here are the twin's estimates, fitted so "
            "that the keyboard runs Dell's three months."
        ),
        limits=f"About {_CAP} F, {_USABLE} J usable, 2.7 V down to a 1.0 V cut-off (estimates)",
        region_ids=["cell", "cell-floor", "leak"],
        options=[
            CatalogOption(
                id="supercapacitor",
                name="A supercapacitor, not a battery",
                summary="Dell: \"Battery Included: N.A (Supercapacitor Rechargeable)\".",
                details=L(
                    novice=(
                        "Dell's page says no battery is included and that "
                        "the keyboard and mouse are powered by rechargeable "
                        "supercapacitors. A supercapacitor stores electric "
                        "charge directly. Nothing has to react chemically, "
                        "which is why it can take charge in seconds. The "
                        "price is that it stores much less energy for its "
                        "size than a battery, and its voltage falls steadily "
                        "as it empties. Dell gives no capacitance, voltage "
                        "or energy for the part."
                    ),
                    standard=(
                        "Dell's page lists \"Battery Included: N.A "
                        "(Supercapacitor Rechargeable)\" and describes the "
                        "pair as supercapacitor-powered. It publishes no "
                        "capacitance, voltage window or energy. A capacitor "
                        "stores charge with no reaction, so it accepts "
                        "charge quickly, stores little, and its voltage "
                        "falls the whole way as it empties."
                    ),
                    expert=(
                        "Dell: supercapacitor, no battery. No C, V or Wh "
                        "published."
                    ),
                ),
            ),
            CatalogOption(
                id="usable-band",
                name=f"Usable energy: about {_USABLE} J",
                summary="The twin's estimate of what Dell's three months implies.",
                details=(
                    f"Solving for the cell that runs 90 days on the twin's "
                    f"estimate of the keyboard's draw gives about {_CAP} F. "
                    f"Between 2.7 V and 1.0 V that cell holds {_USABLE} J, "
                    f"which is {_WH} Wh. A different guess for the draw, the "
                    "voltages or the leakage gives a different cell. Dell "
                    "publishes none of them."
                ),
            ),
            CatalogOption(
                id="cut-off",
                name="The cut-off: 1.0 V",
                summary="The twin's estimate of where the boost converter stops.",
                details=(
                    "The electronics run from a boost converter, and a "
                    "converter needs some input voltage. The twin assumes it "
                    f"stops at 1.0 V. A full cell holds about {_BELOW} J "
                    "below that line, 14% of its energy, which the keyboard "
                    "never uses. Climbing back through that band from empty "
                    "takes 37% of a constant-current charge. Dell does not "
                    "publish a cut-off voltage."
                ),
            ),
            CatalogOption(
                id="leakage",
                name="Leakage: about a sixth of the run",
                summary="The twin's estimate, as one resistor.",
                details=(
                    "The twin assumes the cell leaks 10 µA at 2.7 V, as one "
                    f"resistor. Over 90 days that is about {_LEAKED} J. With "
                    f"no leakage the same cell would run about {_NO_LEAK} "
                    "days, so leakage takes about a sixth of that. A real "
                    "cell self-discharges faster in its first days than one "
                    "resistor shows. Dell publishes no leakage figure."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="charging",
        name="Charging",
        blurb=(
            "The five-second claim and the charging current are Dell's. How "
            "many joules five seconds add is the twin's arithmetic."
        ),
        limits="USB Type-C; keyboard charging current 700 to 820 mA (Dell)",
        region_ids=["usb-source", "usb-c", "charge-circuit"],
        options=[
            CatalogOption(
                id="turbo-charge",
                name="Turbo charge: five seconds for a day",
                summary="Dell: \"Turbo charge in just five seconds for a full day's use.\"",
                details=L(
                    novice=(
                        "Dell says five seconds on the cable give a full day "
                        "of use. On this twin's estimates that works out: "
                        f"five seconds add about {_TURBO_J} joules, enough "
                        f"for about {_TURBO_DAYS} days of typing. There is a "
                        "condition Dell's sentence leaves out. The cell has "
                        "to start at its cut-off, the state of a keyboard "
                        "that has only just stopped. A keyboard left unused "
                        "for a long time has leaked below the cut-off, and "
                        "the first seconds of charge go into getting back up "
                        "to it."
                    ),
                    standard=(
                        "Dell's claim, and the twin's check of it. From the "
                        "cut-off, five seconds at Dell's 820 mA read as "
                        f"current at a 5 V port add {_TURBO_J} J, about "
                        f"{_TURBO_DAYS} days of typing on the twin's "
                        "estimates. From a cell that has leaked below the "
                        "cut-off the same five seconds add no usable energy."
                    ),
                    expert=(
                        f"5 s from the cut-off: +{_TURBO_J} J (estimate). "
                        "From below it: 0 J usable."
                    ),
                ),
            ),
            CatalogOption(
                id="charging-current",
                name="Charging current: 700 to 820 mA",
                summary="Dell's table, which does not say where it is measured.",
                details=(
                    "Dell's specification table lists the keyboard's "
                    "minimum charging current as 700 mA and its maximum as "
                    "820 mA. The page does not say whether that is current "
                    "at the USB port or into the cell. The trace reads it as "
                    "port current: 5 V times 0.82 A is 4.1 W, and the twin "
                    "assumes 85% reaches the cell. Read as cell current, "
                    "five seconds add about 4 J. The claims page shows both."
                ),
            ),
            CatalogOption(
                id="full-charge",
                name="A full charge: not published",
                summary=f"The twin's estimate is about {_FULL_MIN} minutes from the cut-off.",
                details=(
                    "Dell publishes no full-charge time. On the twin's "
                    "estimates the charger fills the cell from the cut-off "
                    f"in about {_FULL_MIN} minutes, and an empty cell needs "
                    f"about {_EMPTY_S} seconds before that to reach the "
                    "cut-off. The estimate ignores the slower finish a real "
                    "charger has near full voltage."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="run-time",
        name="Run time",
        blurb="Dell's figures. The page gives two for the mouse.",
        limits="Keyboard up to 3 months; mouse 1.5 or 2 months (Dell)",
        region_ids=["boost", "keys", "controller", "mouse"],
        options=[
            CatalogOption(
                id="keyboard-three-months",
                name="Keyboard: up to 3 months",
                summary="Dell's copy and Dell's table agree.",
                details=(
                    "Dell's copy says the keyboard lasts up to 3 months on a "
                    "full charge, and the table gives a maximum run time of "
                    "3 months. Dell does not state the usage behind the "
                    "figure. The twin reads it as 90 days of a quarter of an "
                    "8-hour day spent typing, five days a week, which is its "
                    "own assumption."
                ),
            ),
            CatalogOption(
                id="mouse-two-figures",
                name="Mouse: 1.5 months, or 2",
                summary="The same Dell page states both.",
                details=(
                    "Dell's copy says the mouse lasts 1.5 months on a full "
                    "charge. The specification table on the same page gives "
                    "a maximum run time of 2 months. The twin shows both and "
                    "does not choose. The claims page gives the average draw "
                    "and the capacitance each figure would imply."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="wireless",
        name="Wireless",
        blurb="Two ways to reach the computer, both Dell's.",
        limits="Dell Secure Link USB receiver or Bluetooth 6.0, 2.4 GHz (Dell)",
        region_ids=["radio", "receiver"],
        options=[
            CatalogOption(
                id="secure-link",
                name="Dell Secure Link USB receiver (WR3)",
                summary="A USB-A receiver with 128-bit AES encryption.",
                details=(
                    "Dell's page describes the Dell Secure Link USB Receiver "
                    "(WR3) as offering 128-bit AES encryption and lists the "
                    "receiver interface as USB Type A. Dell describes "
                    "push-push storage for the receiver, and the mouse's "
                    "79.45 g includes the 1.7 g receiver."
                ),
            ),
            CatalogOption(
                id="bluetooth",
                name="Bluetooth 6.0",
                summary="Dell's table lists Bluetooth version 6.0.",
                details=(
                    "Dell's table gives the wireless technology as "
                    "Bluetooth/RF at 2.40 GHz and the Bluetooth version as "
                    "6.0, and the page describes switching between the "
                    "receiver and Bluetooth for more than one device. Dell "
                    "does not publish how many devices can be paired on "
                    "this page."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="the-pair",
        name="The keyboard and the mouse",
        blurb="What is in the box, from Dell's page.",
        limits="Keyboard 512.5 g; mouse 79.45 g (Dell)",
        region_ids=["keys", "mouse"],
        options=[
            CatalogOption(
                id="keyboard",
                name="Compact keyboard",
                summary="Low-profile scissor keys, no backlight, 512.5 g.",
                details=(
                    "Dell lists scissor key switches, nine programmable "
                    "keys, adjustable tilt, no backlight, and legends for "
                    "Windows and macOS. It measures 14.21 x 4.78 x 0.82 in "
                    "and weighs 512.5 g with its supercapacitor."
                ),
            ),
            CatalogOption(
                id="mouse-ms746",
                name="Mouse MS746",
                summary="Optical, 1,600 dpi by default, 400 to 6,000.",
                details=(
                    "Dell lists an optical sensor adjustable from 400 to "
                    "6,000 dpi with 1,600 as the default, five buttons of "
                    "which three are programmable, and silent clicking. "
                    "Dell calls it the world's lightest supercapacitor "
                    "rechargeable mouse, a claim the twin repeats and has "
                    "not checked."
                ),
            ),
            CatalogOption(
                id="materials-and-warranty",
                name="Materials, warranty and price",
                summary=f"71% recycled plastic, 3 years, {PRICE}.",
                details=(
                    "Dell states 71% post-consumer recycled plastic by "
                    "plastic weight (72% for the keyboard, 64% for the "
                    "mouse) and a 3-year limited hardware warranty with "
                    f"Advanced Exchange. The Dell Price on the US page was "
                    f"{PRICE} when it was read on {cell.READ_ON}."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="published",
        name="Published and not published",
        blurb="Which numbers are Dell's, which are the twin's, and where Dell's page disagrees with itself.",
        limits="Cell data: not published",
        region_ids=[],
        options=[
            CatalogOption(
                id="dell-states",
                name="What Dell states",
                summary="Run times, five seconds, charging current, the rest of the table.",
                details=(
                    "From the product page: supercapacitor power with no "
                    "battery; keyboard up to 3 months; five seconds of "
                    "charge for a full day's use; USB Type-C charging; "
                    "keyboard charging current 700 to 820 mA; the wireless, "
                    "size, weight, recycled-content and warranty figures."
                ),
            ),
            CatalogOption(
                id="dell-does-not-state",
                name="What Dell does not state",
                summary="Everything about the cell.",
                details=(
                    "No capacitance, cell voltage, cut-off voltage, leakage, "
                    "power draw or full-charge time appears on the product "
                    "page. The User's Guide was not read for this twin: "
                    "Dell's support pages refused the request. Every such "
                    "figure in the twin is an estimate and is labelled so."
                ),
            ),
            CatalogOption(
                id="page-disagrees",
                name="Where Dell's page disagrees with itself",
                summary="Two mouse run times and two mouse charging entries.",
                details=(
                    "The mouse lasts 1.5 months in the copy and 2 months in "
                    "the table. The mouse's maximum charging power is 11 W "
                    "in the table and \"tbd in P3\" under Additional "
                    "Information. The twin shows both in each case."
                ),
            ),
        ],
    ),
]
