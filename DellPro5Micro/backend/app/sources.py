"""The same day on a USB-C monitor's power (TI-010): prose and assembly.

Pure data. The arithmetic is :func:`app.engine.source_table`.

Acceptance. Dell's Setup and Specifications page for the P5M1260 (back view,
read through a summarising fetch) gives the rear Type-C port "up to 100 W
Power In" and names a 100 W USB Type-C adapter as the alternative:
https://www.dell.com/support/manuals/en-us/dell-pro-p5m1260-micro/dellpro5-micro-p5m1260_ss_a00/back-view?guid=guid-023c65dd-0854-4bac-9f78-4c3d8b0082c2&lang=en-us
No minimum input was found there or in search results, so every rating below
100 W reads "unpublished", never "not accepted".
"""

from __future__ import annotations

from .engine import USB_C_ADAPTER_RATING_W, USB_C_SOURCE_RATINGS_W, source_table
from .leveling import L
from .models import MonitorExample, SourceColumn, SourcesResponse

TITLE = "The same day on a USB-C monitor's power"

INTRO = L(
    standard=(
        "The rear Type-C port takes the machine's power, so a monitor can be "
        "the adapter. Each column puts the day's own loads against a USB-C "
        "source of that rating. A cell says how much the source has left, or "
        "how much more the step asks than the source offers. The loads do "
        "not change from column to column."
    ),
    novice=(
        "The Type-C socket on the back can take in power, so a monitor with a "
        "power-giving USB-C cable can stand in for the brick on the floor. "
        "Monitors offer different amounts of power, measured in watts. Each "
        "column below takes the same day, with the same power use at every "
        "step, and compares it with one of those amounts. A cell says how many "
        "watts are left over, or how many more the computer asks for than "
        "that source can give."
    ),
    expert=(
        "Trace loads vs. USB-C source ratings via the rear PD-in port. Cells: "
        "headroom or shortfall; loads held constant."
    ),
)

CAVEAT = L(
    standard=(
        "What the machine does when a step asks more than the source offers "
        "is not published, and the twin does not model it. A few watts of "
        "headroom is not a safety margin: a bus-powered drive can ask for "
        "more than this twin's figure. A monitor's advertised wattage is its "
        "maximum and may fall when its own ports are loaded. The watts per "
        "component are illustrative, so which cells fit is illustrative too. "
        "What is left for the ports is arithmetic on the source's rating, not "
        "the ports' own limit, which is not published either."
    ),
    novice=(
        "Dell does not say what the computer does when it wants more power "
        "than the monitor can give, so this page does not guess. A few spare "
        "watts is not a promise that all is well: a portable drive that takes "
        "its power from the computer can ask for more than we assumed. The "
        "wattage printed for a monitor is the most it can give, and it may "
        "give less when other things are plugged into the monitor. The power "
        "figures for the parts inside the computer are our estimates, so "
        "which boxes fit is an estimate too. The number left for the ports "
        "(the sockets where drives and phones plug in) is only a subtraction. "
        "It is not how much those sockets can hand out, which is not published."
    ),
    expert=(
        "Over-source behaviour unpublished, not modelled. Component watts "
        "illustrative; monitor PD figures are maxima; port figure is "
        "arithmetic, not a port limit."
    ),
)

NAMED = L(
    standard="Dell names a 100 W USB-C adapter for this model.",
    novice="Dell lists a 100-watt USB-C power adapter for this computer.",
    expert="Dell-listed: 100 W USB-C.",
)

UNPUBLISHED = L(
    standard="Acceptance unpublished: Dell states no minimum input.",
    novice=(
        "Not known: Dell does not say what the smallest usable power source "
        "is, so we cannot say the computer will accept this one."
    ),
    expert="Minimum PD input unpublished.",
)

EXAMPLES = [
    MonitorExample(
        name="Dell Pro P 27 Conferencing (P2726DEB)",
        source_watts=90.0,
        basis="up to 90 W, Dell's figure",
        directory="DellProP27Conferencing",
        dev_port=5291,
    ),
    MonitorExample(
        name="Alienware 39 OLED (AW3926QW)",
        source_watts=90.0,
        basis="90 W, as reported",
        directory="DellAlienwareOLED39",
        dev_port=5244,
    ),
]


def sources_response() -> SourcesResponse:
    """A fresh response; the day against every source rating."""
    columns = []
    for watts in USB_C_SOURCE_RATINGS_W:
        named = watts == USB_C_ADAPTER_RATING_W
        columns.append(
            SourceColumn(
                source_watts=watts,
                acceptance="dell-names-it" if named else "unpublished",
                acceptance_note=NAMED if named else UNPUBLISHED,
                steps=source_table(watts),
            )
        )
    return SourcesResponse(
        title=TITLE, intro=INTRO, caveat=CAVEAT, sources=columns, examples=EXAMPLES
    )
