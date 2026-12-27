"""Map of the Alienware Pro Wireless Gaming Mouse around one button press,
annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of where a press goes, not a drawing of the product
(project scope guardrail). Dell does not publish the mouse's internal
design; the blocks are the functions any mouse of this kind needs, and the
descriptions say which statements are Dell's.

The drawing makes the twin's argument in space. A press moves left to right:
the switch and the sensor, the controller, then one of two ways out, the
2.4 GHz radio to the dongle or the USB-C port to the cable, and the
computer. Under the way out is one report interval drawn to scale, which is
where the press waits: the frontend marks the average wait at half of it
and the worst at all of it.
"""

from __future__ import annotations

from . import mouse
from .leveling import L
from .models import MapLink, MouseAnatomy, MouseRegion, SourceLink, Stat

PRODUCT_PAGE = mouse.PRODUCT_PAGE

_FACT = {f.id: f.text for f in mouse.DELL}

#: The price on Dell's US page when it was read (``mouse.READ_ON``).
PRICE = _FACT["price"]

_NONE = " Dell publishes no figure for it."

ANATOMY = MouseAnatomy(
    id="alienware-pro-wireless-mouse",
    name="Alienware Pro Wireless Gaming Mouse",
    vendor="Dell Technologies",
    form_factor="Symmetrical wireless gaming mouse, under 60 g, 4.90 x 2.50 x 1.60 in (Dell)",
    generation="2.4 GHz through a USB-C dongle at up to 4 kHz; 8 kHz on the cable",
    year=2026,
    width=100,
    height=54,
    overview=L(
        novice=(
            "This is a wireless gaming mouse from Dell's Alienware brand. A "
            "mouse does not tell the computer about a click the instant it "
            "happens. It sends short messages called reports at a steady "
            "rate, and a click goes out with the next one. This mouse can "
            "send 1,000 or 4,000 reports a second over its radio, and 8,000 "
            "on its cable. Dell says a charge lasts 120 hours at 1,000 and "
            "32 hours at 4,000. This twin follows one click across the map, "
            "from the finger on the left to the computer on the right, and "
            "asks what the faster setting buys and what it costs. The "
            "answer in one line: a click waits half the gap between two "
            "reports on average, so going from 1,000 to 4,000 saves three "
            "eighths of a thousandth of a second and takes 88 hours off the "
            "battery. Battery figures other than Dell's two are this twin's "
            "estimates."
        ),
        plain=(
            "The Alienware Pro Wireless Gaming Mouse sends reports at 1 or "
            "4 kHz over its radio and 8 kHz on its cable. Dell states 120 "
            "hours at 1 kHz and 32 hours at 4 kHz. A click waits half the "
            "gap between reports on average, so 4 kHz saves 0.375 ms "
            "against 1 kHz and costs 88 hours. The map follows one click "
            "from the switch to the computer. Run times at other rates are "
            "the twin's estimates."
        ),
        standard=(
            "The Alienware Pro Wireless Gaming Mouse reports at 1 kHz or 4 "
            "kHz over 2.4 GHz and at 8 kHz on its cable. Dell states up to "
            "32 hours at 4 kHz and 120 hours at 1 kHz, \"0.25ms response "
            "times\" at 4 kHz, 26,000 DPI and 650 inches a second. The "
            "twin's one idea is that a press waits half the report interval "
            "on average and the whole interval at worst: Dell's 0.25 ms is "
            "the interval, the average at 4 kHz is 0.125 ms, and against 1 "
            "kHz that is 0.375 ms saved for 3.75 times the drain. Read as a "
            "straight line in report rate, Dell's two run times put about "
            "92% of the 1 kHz drain on reports. The map follows the press "
            "from switch and sensor through the controller to the radio or "
            "the cable, with one report interval drawn to scale beneath."
        ),
        technical=(
            "Alienware Pro Wireless: 1 and 4 kHz on 2.4 GHz, 8 kHz wired. "
            "Dell: 120 h at 1 kHz, 32 h at 4 kHz, \"0.25ms\" at 4 kHz, "
            "26,000 DPI, 650 in/s. Twin: mean wait = interval / 2; line "
            "through the two run times, 91.7% of the 1 kHz drain on "
            "reports; signed 16-bit report assumed. Map: switch, sensor, "
            "controller, radio or USB-C, dongle or cable, host."
        ),
        expert=(
            "Dell: 120 h / 32 h at 1 / 4 kHz, 8 kHz wired. Twin: mean wait "
            "= interval / 2; linear drain; 16-bit report assumed."
        ),
    ),
    regions=[
        MouseRegion(
            id="switch", kind="input", label="Optical switch", zone="mouse",
            x=5, y=5, w=17, h=10,
            description=(
                "The switch under a button. Dell describes \"Magnetic-Force "
                "Keyplates with optical switches\", \"faster button debounce "
                "times\" and a click durability of up to 70 million clicks. "
                "An optical switch reads a beam of light being cut, so there "
                "is no metal contact whose bounce has to be waited out. Dell "
                "gives no debounce time, and the twin adds none."
            ),
        ),
        MouseRegion(
            id="sensor", kind="sensor", label="Optical sensor", zone="mouse",
            x=5, y=21, w=17, h=10,
            description=(
                "The sensor that counts motion. Dell's table gives a "
                "movement resolution of 26,000 DPI, a tracking speed of 650 "
                "inches a second and a maximum acceleration of 50 g. At "
                "both ceilings at once the sensor adds 16.9 million counts "
                "a second, and each report carries the counts since the "
                "last one."
            ),
        ),
        MouseRegion(
            id="controller", kind="soc", label="Controller", zone="mouse",
            x=28, y=12, w=16, h=12,
            description=(
                "The chip that reads the switches and the sensor and builds "
                "each report. The report rate is its clock: 1 kHz, 4 kHz or "
                "8 kHz in Dell's table, set in Alienware Command Center. "
                "Dell publishes no report format. The twin assumes each "
                "axis of motion is a signed 16-bit number, which holds "
                "32,767 counts."
            ),
        ),
        MouseRegion(
            id="radio", kind="radio", label="2.4 GHz radio", zone="mouse",
            x=50, y=5, w=14, h=10,
            description=(
                "The radio in the mouse. Dell gives the wireless operating "
                "frequency as 2.40 GHz and offers up to 4 kHz over it. "
                "Every report is a transmission, which is why the report "
                "rate shows in the run time: on the twin's reading of "
                "Dell's two figures, reports are about 92% of the drain at "
                "1 kHz and about 98% at 4 kHz. Bluetooth is not mentioned "
                "on the page."
            ),
        ),
        MouseRegion(
            id="usb-c", kind="dcin", label="USB-C port", zone="mouse",
            x=50, y=21, w=14, h=10,
            description=(
                "The mouse's USB Type-C port. It charges the cell, at 1.50 "
                "W in Dell's table, and it is the wired mode: Dell offers 8 "
                "kHz on the cable only, with \"0.125ms response times\". "
                "Dell lists no charger in the box."
            ),
        ),
        MouseRegion(
            id="cell", kind="battery", label="Li-ion polymer cell", zone="mouse",
            x=28, y=30, w=16, h=10,
            description=(
                "The battery. Dell's table gives the chemistry as lithium "
                "ion polymer and the page states up to 32 hours at 4 kHz, "
                "120 hours at 1 kHz and 6 hours of 1 kHz play from a "
                "5-minute charge. Dell does not state its capacity on the "
                "page read for this twin. Five minutes at 1.50 W is at most "
                "0.125 Wh, which bounds the cell at 2.5 Wh; the figures "
                "page shows the working."
            ),
        ),
        MouseRegion(
            id="interval", kind="timing", label="One report interval", zone="mouse",
            x=5, y=44, w=59, h=8,
            description=(
                "The time between two reports, drawn to scale for the rate "
                "being played: 1 ms at 1 kHz, 0.25 ms at 4 kHz, 0.125 ms at "
                "8 kHz. A press lands somewhere in it and waits for its "
                "right-hand end. The mark at the middle is the average "
                "wait; the full width is the worst. Dell's \"0.25ms "
                "response times\" at 4 kHz is the full width."
            ),
        ),
        MouseRegion(
            id="dongle", kind="wireless", label="USB-C dongle", zone="desk",
            x=72, y=5, w=12, h=10,
            description=(
                "The receiver. Dell's table gives the wireless receiver "
                "interface as USB Type-C, and the page says the dongle "
                "stores in a recess in the mouse. It turns each radio "
                "report into a USB report for the computer." + _NONE
            ),
        ),
        MouseRegion(
            id="cable", kind="cable", label="2 m cable", zone="desk",
            x=72, y=21, w=12, h=10,
            description=(
                "The cable in the box: Dell lists a 2 m light, "
                "ultra-flexible braided cable, 6.56 ft, detachable. With it "
                "plugged in the mouse is powered and charged from the "
                "computer and can report at 8 kHz."
            ),
        ),
        MouseRegion(
            id="host", kind="host", label="Computer", zone="computer",
            x=89, y=5, w=9, h=26,
            description=(
                "The computer's USB port, with the dongle or the cable in "
                "it. Dell lists Windows 10 and Alienware Command Center "
                "6.1 or later for setting the report rate and DPI. What "
                "happens to the click after this port is the NvidiaReflex "
                "twin's subject: its first stage is this mouse's stage."
            ),
        ),
    ],
    links=[
        MapLink(a="switch", b="controller", kind="signal"),
        MapLink(a="sensor", b="controller", kind="signal"),
        MapLink(a="controller", b="radio", kind="signal"),
        MapLink(a="controller", b="usb-c", kind="signal"),
        MapLink(a="radio", b="dongle", kind="radio"),
        MapLink(a="dongle", b="host", kind="usb"),
        MapLink(a="usb-c", b="cable", kind="usb"),
        MapLink(a="cable", b="host", kind="usb"),
        MapLink(a="cell", b="controller", kind="power"),
        MapLink(a="usb-c", b="cell", kind="charge"),
    ],
    stats=[
        Stat(label="Report rates (Dell)", value="1 kHz, 4 kHz, 8 kHz; \"4KHz wireless\", \"8KHz wired\""),
        Stat(label="Battery life (Dell)", value="Up to 32 hours at 4 kHz or 120 hours at 1 kHz"),
        Stat(label="Fast charge (Dell)", value="5-minute charge for 6 hours of 1 kHz play"),
        Stat(label="Response times (Dell)", value="0.25 ms at 4 kHz wireless, 0.125 ms at 8 kHz wired"),
        Stat(label="Average wait for the next report (the twin)", value="0.125 ms at 4 kHz, 0.0625 ms at 8 kHz, 0.5 ms at 1 kHz"),
        Stat(label="Run time at any other rate", value="An estimate from Dell's two figures"),
        Stat(label="Battery chemistry (Dell)", value="Lithium ion polymer"),
        Stat(label="Battery capacity", value="Not on the page read; at most 2.5 Wh by the twin's arithmetic"),
        Stat(label="Charging power (Dell)", value="1.50 W minimum and maximum; no charger included"),
        Stat(label="Resolution and speed (Dell)", value="26,000 DPI; 650 in/s; 50 g"),
        Stat(label="Report format", value="Not published; the twin assumes 16 bits an axis"),
        Stat(label="Switches (Dell)", value="Optical, Magnetic-Force Keyplates; up to 70 million clicks"),
        Stat(label="Debounce time", value="Not published"),
        Stat(label="Wireless (Dell)", value="2.40 GHz; USB Type-C receiver that stores in the mouse"),
        Stat(label="Cable (Dell)", value="2 m braided, detachable"),
        Stat(label="Weight (Dell)", value="2.08 oz; under 60 g"),
        Stat(label="Size (Dell)", value="4.90 x 2.50 x 1.60 in"),
        Stat(label="Buttons (Dell)", value="6 programmable"),
        Stat(label="Recycled plastic (Dell)", value="82% post-consumer"),
        Stat(label="Warranty (Dell)", value="2 years, limited"),
        Stat(label=f"Dell Price, US, read {mouse.READ_ON} (Dell)", value=PRICE),
    ],
    sources=[
        SourceLink(
            label=(
                "Dell: Alienware Pro Wireless Gaming Mouse product page "
                "(report rates, battery life, fast charge, response times, "
                "charging power, chemistry, DPI, tracking speed, switches, "
                "wireless, weight, warranty, price)"
            ),
            url=PRODUCT_PAGE,
        ),
    ],
)


INTRO_TITLE = L(
    novice="One click on a wireless mouse, and what a faster setting really buys",
    plain="One click at 4,000 reports a second: what it buys, what it costs",
    standard="One press at 4 kHz: half the interval, 3.75 times the drain",
    technical="Alienware Pro Wireless click trace: report interval, drain line, report width",
    expert="Click trace at 4 kHz",
)

INTRO = L(
    novice=(
        "Follow one click from the finger to the computer. The mouse sends "
        "reports at a steady rate, 4,000 a second here, and the click has "
        "to wait for the next one. Watch two numbers as you play: how long "
        "the click waits, and how long the battery lasts. Dell says the "
        "response time at this setting is 0.25 milliseconds. That is the "
        "longest a click can wait; the usual wait is half of it. Dell also "
        "says the battery lasts 32 hours at this setting and 120 hours at "
        "1,000 reports a second. Pick another rate under the map to see the "
        "same click there. Battery figures at the other rates are this "
        "twin's estimates, worked out from Dell's two."
    ),
    plain=(
        "Follow one click from the switch to the computer at 4 kHz. Watch "
        "the wait for the next report and the battery life. Dell's 0.25 ms "
        "is the longest wait; the usual one is half. Dell states 32 hours "
        "here and 120 hours at 1 kHz. Other rates are under the map, with "
        "run times estimated from those two figures."
    ),
    standard=(
        "Follow one press from the switch to the computer's USB port at 4 "
        "kHz wireless. Two quantities run beside the map: the wait for the "
        "next report, which is half the interval on average and the whole "
        "interval at worst, and the drain relative to 1 kHz, which Dell's "
        "two run times fix as a straight line in report rate. Dell states "
        "the rates, the two run times, the response times and the sensor's "
        "ceilings; the line, the run time at any other rate and the 16-bit "
        "report are the twin's."
    ),
    technical=(
        "Press trace at 4 kHz: idle, press, switch, sample, report, "
        "dongle, host. Invariants: mean wait = interval / 2; drain = fixed "
        "+ reports. Drain line from Dell's 120 h and 32 h. Other rates by "
        "scenario."
    ),
    expert=(
        "4 kHz: 0.125 ms mean, 0.25 ms worst, 3.75x drain, 32 h (Dell). "
        "Line and 16-bit report are estimates."
    ),
)
