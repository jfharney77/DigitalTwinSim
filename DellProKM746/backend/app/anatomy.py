"""Map of the Dell Pro 7 Rechargeable Compact Keyboard (KM746) around its
supercapacitor, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of where the energy goes, not a drawing of the
product (project scope guardrail). Dell does not publish the keyboard's
internal design; the blocks are the functions any device of this kind needs,
and the descriptions say which statements are Dell's.

The drawing makes the twin's argument in space. Energy moves left to right:
a USB source, the USB-C port, a charge circuit, the cell, a boost converter,
the electronics. The cell is drawn as two bands whose heights are in
proportion to voltage: 1.7 V of usable band on top and 1.0 V of floor below
it. Charge enters at the floor and the boost converter draws from the band
above it, so a charge that does not fill the floor reaches nothing. Under
the cell is its leak, which needs no other block to be lit.
"""

from __future__ import annotations

from . import cell
from .leveling import L
from .models import KmAnatomy, KmRegion, MapLink, SourceLink, Stat

PRODUCT_PAGE = cell.PRODUCT_PAGE

#: The price on Dell's US page when it was read (``cell.READ_ON``).
PRICE = "$94.99"

_EST = " The figure is the twin's estimate; Dell publishes none."

#: Map units per volt in the cell's two bands.
UNITS_PER_VOLT = 10.0

ANATOMY = KmAnatomy(
    id="km746",
    name="Dell Pro 7 Rechargeable Compact Keyboard and Mouse · KM746",
    vendor="Dell Technologies",
    form_factor="Compact wireless keyboard, 512.5 g, and a 79.45 g mouse (MS746), each on a rechargeable supercapacitor (Dell)",
    generation="Dell Secure Link USB receiver and Bluetooth 6.0; USB-C charging",
    year=2026,
    width=100,
    height=54,
    overview=L(
        novice=(
            "This is a wireless keyboard and mouse from Dell with no battery "
            "in either one. Each stores its energy in a supercapacitor, a "
            "part that holds electric charge directly. Dell makes two claims "
            "about it: the keyboard runs up to 3 months on a charge, and "
            "five seconds on the cable give a full day of use. Dell says "
            "nothing about the part itself, so this twin works out what kind "
            "of cell would make both claims true, and every figure for the "
            "cell is the twin's estimate. Three things separate a capacitor "
            "from a battery. Its voltage falls all the way down as it "
            "empties. The electronics stop at a cut-off voltage well above "
            "zero. And it slowly leaks by itself. The map follows the energy "
            "from left to right: the cable, the charge circuit, the cell, a "
            "converter, and the keys and radio. The cell is drawn in two "
            "bands, the part the keyboard can use on top and the part below "
            "the cut-off underneath."
        ),
        plain=(
            "The Dell Pro 7 Rechargeable Compact Keyboard and Mouse (KM746) "
            "run on supercapacitors, not batteries. Dell claims up to 3 "
            "months for the keyboard and a full day from a five-second "
            "charge, and publishes no figures for the cell. The twin fits a "
            "cell to those claims; its figures are estimates. A capacitor's "
            "voltage falls as it empties, the electronics stop at a cut-off "
            "voltage, and the cell leaks on its own. The map runs left to "
            "right from the cable to the keys, with the cell drawn as a "
            "usable band above a band below the cut-off."
        ),
        standard=(
            "The Dell Pro 7 Rechargeable Compact Keyboard and Mouse (KM746, "
            "mouse MS746) store energy in rechargeable supercapacitors. Dell "
            "states up to 3 months for the keyboard, 1.5 months for the "
            "mouse in its copy and 2 months in its table, five seconds of "
            "charge for a full day, and a keyboard charging current of 700 "
            "to 820 mA. It publishes no capacitance, voltage or leakage. The "
            "twin's one idea is that a capacitor's energy is half C V "
            "squared: the voltage falls the whole way, a boost converter "
            "stops at a cut-off above zero, and the cell leaks. Those three "
            "facts give the size of cell the three months implies, about "
            "0.2 Wh on the twin's estimates, and the one case where five "
            "seconds buy nothing. The map follows the energy left to right "
            "and draws the cell as two bands, usable above and below the "
            "cut-off beneath."
        ),
        technical=(
            "KM746: supercapacitor keyboard and mouse, USB-C charging, Dell "
            "Secure Link receiver and Bluetooth 6.0. Dell: 3 months, 5 s for "
            "a day, 700 to 820 mA. Twin: fitted 223 F cell, 2.7 V to a 1.0 V "
            "cut-off, 85% boost, 10 µA leak, all estimates. Map: source, "
            "port, charge circuit, cell in two bands, boost, electronics."
        ),
        expert=(
            "KM746. Dell: 3 months, 5 s per day, 0.82 A. Twin: half C V "
            "squared, cut-off, leak; cell fitted, all estimates."
        ),
    ),
    regions=[
        KmRegion(
            id="usb-source", kind="adapter", label="USB power", zone="supply",
            x=2, y=10, w=12, h=12,
            description=(
                "Whatever the cable is plugged into: a charger or a "
                "computer's USB port. Dell's page lists a USB-C to USB-C "
                "charging cable in the box and lists no charger. The twin assumes "
                "USB's default 5 V, which is a definition and not a figure "
                "from Dell."
            ),
        ),
        KmRegion(
            id="usb-c", kind="dcin", label="USB-C port", zone="keyboard",
            x=18, y=10, w=9, h=12,
            description=(
                "The keyboard's charging port. Dell's table gives the "
                "charging interface as USB Type-C and the keyboard's "
                "charging current as 700 mA minimum and 820 mA maximum. The "
                "page does not say whether that current is measured at the "
                "port or at the cell. The trace reads it as current at the "
                "port; the claims page shows both readings."
            ),
        ),
        KmRegion(
            id="charge-circuit", kind="charger", label="Charge circuit", zone="keyboard",
            x=31, y=10, w=12, h=12,
            description=(
                "The circuit between the port and the cell. A capacitor has "
                "no chemistry to wait for, so it takes charge as fast as "
                "this circuit supplies it. In the trace it delivers 85% of "
                "the port's power to the cell, limited to the current that "
                "power gives at the cut-off voltage." + _EST
            ),
        ),
        KmRegion(
            id="cell", kind="store", label="Supercapacitor", zone="keyboard",
            x=47, y=3, w=15, h=17,
            description=(
                "The cell's usable band: the energy between full, 2.7 V, "
                "and the 1.0 V cut-off. Dell says the keyboard and mouse use "
                "rechargeable supercapacitors and that no battery is "
                "included. It publishes no capacitance. The twin's cell is "
                "about 223 F, the size at which Dell's 3 months comes out on "
                "the twin's estimates of the keyboard's draw, and it holds "
                "about 700 J in this band. The band's height is 1.7 V of "
                "the cell's 2.7 V, and it holds 86% of the energy, because "
                "energy goes as voltage squared."
            ),
        ),
        KmRegion(
            id="cell-floor", kind="store", label="Below the cut-off", zone="keyboard",
            x=47, y=20, w=15, h=10,
            description=(
                "The same cell below 1.0 V. The boost converter cannot run "
                "from less, so the energy here, about 111 J in a full cell, "
                "never reaches the keys. It is 14% of the cell's energy and "
                "37% of its voltage. A charge fills this band first: a cell "
                "left to leak below the cut-off has to be brought back up "
                "through it before the keyboard works." + _EST
            ),
        ),
        KmRegion(
            id="leak", kind="loss", label="Self-discharge", zone="keyboard",
            x=47, y=33, w=15, h=7,
            description=(
                "The cell's own leakage, which needs nothing to be switched "
                "on. The twin models it as one resistor that passes 10 µA "
                "at 2.7 V. Over the 90-day run it takes about 115 J, and "
                "without it the same cell would run about 108 days. A real "
                "cell loses charge faster in its first days than one "
                "resistor shows." + _EST
            ),
        ),
        KmRegion(
            id="boost", kind="dcdc", label="Boost converter", zone="keyboard",
            x=66, y=10, w=11, h=12,
            description=(
                "The converter that lifts the cell's falling voltage to the "
                "steady supply the chips need. It is why the keyboard works "
                "the same at 2.7 V and at 1.1 V, and why it stops at a "
                "cut-off: below about 1.0 V in this twin the converter "
                "cannot run. The twin assumes 85% efficiency." + _EST
            ),
        ),
        KmRegion(
            id="keys", kind="input", label="Key matrix", zone="keyboard",
            x=81, y=3, w=17, h=9,
            description=(
                "The keys. Dell describes low-profile scissor keys, nine "
                "programmable keys, legends for Windows and macOS and no "
                "backlight. The twin assumes the keyboard draws 0.6 mW "
                "while being typed on and 30 µW asleep, and that it is "
                "typed on for a quarter of an 8-hour day, five days a week."
                + _EST
            ),
        ),
        KmRegion(
            id="controller", kind="soc", label="Controller", zone="keyboard",
            x=81, y=14, w=17, h=9,
            description=(
                "The chip that scans the keys and decides when to sleep. "
                "Dell's page lists a low battery indicator among the "
                "keyboard's features. Dell does not publish the voltage at "
                "which the keyboard stops; the 1.0 V cut-off is the twin's."
            ),
        ),
        KmRegion(
            id="radio", kind="radio", label="Radio", zone="keyboard",
            x=81, y=25, w=17, h=9,
            description=(
                "The 2.4 GHz radio. Dell's page lists two ways to connect: "
                "the Dell Secure Link USB receiver (WR3), with 128-bit AES "
                "encryption, and Bluetooth 6.0. The radio's share of the "
                "keyboard's draw is inside the twin's single estimate for "
                "typing."
            ),
        ),
        KmRegion(
            id="mouse", kind="peripheral", label="Mouse · MS746, its own cell", zone="desk",
            x=18, y=42, w=44, h=10,
            description=(
                "The mouse in the box, with a supercapacitor of its own. "
                "Dell's page gives it two run times: 1.5 months in the "
                "marketing copy and 2 months in the specification table. "
                "The page also gives a maximum charging power of 11 W in "
                "one table and \"tbd in P3\" in another. The trace follows "
                "the keyboard's cell; the claims page shows both mouse "
                "figures and what each implies."
            ),
        ),
        KmRegion(
            id="receiver", kind="client", label="Computer", zone="desk",
            x=81, y=42, w=17, h=10,
            description=(
                "The computer, with the Dell Secure Link USB receiver in a "
                "USB-A port or a Bluetooth link. Dell lists Windows and "
                "macOS support and Dell Display and Peripheral Manager for "
                "programming the keys. Nothing here draws from the "
                "keyboard's cell."
            ),
        ),
    ],
    links=[
        MapLink(a="usb-source", b="usb-c", kind="charge"),
        MapLink(a="usb-c", b="charge-circuit", kind="charge"),
        MapLink(a="charge-circuit", b="cell-floor", kind="charge"),
        MapLink(a="cell", b="boost", kind="discharge"),
        MapLink(a="boost", b="keys", kind="power"),
        MapLink(a="boost", b="controller", kind="power"),
        MapLink(a="boost", b="radio", kind="power"),
        MapLink(a="cell-floor", b="leak", kind="leak"),
        MapLink(a="radio", b="receiver", kind="radio"),
    ],
    stats=[
        Stat(label="Energy storage (Dell)", value="Rechargeable supercapacitor; no battery included"),
        Stat(label="Keyboard run time (Dell)", value="Up to 3 months"),
        Stat(label="Mouse run time (Dell, marketing copy)", value="1.5 months"),
        Stat(label="Mouse run time (Dell, specification table)", value="2 months"),
        Stat(label="Turbo charge (Dell)", value="5 seconds for a full day's use"),
        Stat(label="Charging (Dell)", value="USB Type-C; keyboard charging current 700 to 820 mA"),
        Stat(label="Mouse charging (Dell)", value="11 W maximum in one table, \"tbd in P3\" in another; 500 mA minimum"),
        Stat(label="Cell the 3 months implies (the twin's estimate)", value="About 223 F; 700 J usable, 0.19 Wh"),
        Stat(label="Capacitance, cell voltage, leakage, power draw", value="Not published; the twin's estimates"),
        Stat(label="Full-charge time", value="Not published"),
        Stat(label="Wireless (Dell)", value="Dell Secure Link USB receiver (WR3), Bluetooth 6.0, 2.4 GHz"),
        Stat(label="Mouse resolution (Dell)", value="1,600 dpi, adjustable from 400 to 6,000"),
        Stat(label="Weight (Dell)", value="Keyboard 512.5 g; mouse 79.45 g with its 1.7 g receiver"),
        Stat(label="Keyboard size (Dell)", value="14.21 x 4.78 x 0.82 in"),
        Stat(label="Recycled plastic (Dell)", value="71% post-consumer (keyboard 72%, mouse 64%)"),
        Stat(label="Warranty (Dell)", value="3 years, Advanced Exchange"),
        Stat(label=f"Dell Price, US, read {cell.READ_ON} (Dell)", value=PRICE),
        Stat(label="The year in the drawer", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label=(
                "Dell: Dell Pro 7 Rechargeable Compact Keyboard and Mouse KM746 "
                "product page (supercapacitor, run times, five-second charge, "
                "charging current, wireless, weights, recycled content, warranty, price)"
            ),
            url=PRODUCT_PAGE,
        ),
    ],
)


INTRO_TITLE = L(
    novice="A keyboard with no battery, and what five seconds of charge can do",
    plain="Three months on a capacitor, a day from five seconds",
    standard="One supercapacitor cell: three months down, five seconds up",
    technical="KM746 cell trace: half C V squared, cut-off, leakage",
    expert="KM746 supercapacitor trace",
)

INTRO = L(
    novice=(
        "Follow the energy store inside one keyboard. It starts full, runs "
        "for three months while its voltage falls, and stops when the "
        "voltage gets too low for the electronics. Then it gets five seconds "
        "on a USB-C cable, which Dell says is enough for a day. After that "
        "it sits in a drawer for a year, and the same five seconds do "
        "nothing. Watch two numbers as you play: the volts in the cell, and "
        "the joules the keyboard can actually use, which are only the ones "
        "above the cut-off. Dell's claims are the three months and the five "
        "seconds. The size of the cell, its voltages and its leak are this "
        "twin's estimates, picked so that the three months comes out."
    ),
    plain=(
        "Follow one cell: full, three months of typing, the cut-off, a "
        "five-second charge and the day it buys, a year in a drawer, a "
        "five-second charge that buys nothing, and a full charge. Watch the "
        "cell's volts and the usable joules, which are the ones above the "
        "cut-off. The three months and the five seconds are Dell's. The "
        "cell's figures are the twin's estimates."
    ),
    standard=(
        "Follow one supercapacitor cell through a full charge, 90 days of "
        "typing, the cut-off, a five-second charge and the day it buys, a "
        "year unused and a five-second charge that buys nothing. Two "
        "quantities run beside the map and never trade places: the joules "
        "stored, and the joules above the cut-off that the electronics can "
        "use. The ledger under the map places every joule on every step. "
        "Dell states the run time, the five seconds and the charging "
        "current; the cell is fitted to them, and each of its figures is an "
        "estimate."
    ),
    technical=(
        "Cell trace: full, day 30, day 60, cut-off at day 90, 5 s charge, "
        "one day, 365 days stored, 5 s charge, fill. Invariant: energy in = "
        "delivered + converter loss + leaked + usable + below cut-off. Cell "
        "fitted to Dell's 3 months; charger from Dell's 820 mA at 5 V."
    ),
    expert=(
        "223 F fitted, 2.7 to 1.0 V. 5 s from cut-off: 17 J. From 0.59 V: "
        "0 J usable. Estimates."
    ),
)
