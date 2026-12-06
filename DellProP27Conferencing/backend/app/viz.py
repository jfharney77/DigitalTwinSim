"""What the shared chart components draw for DellProP27Conferencing.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

WALL = "Wall socket"

POWER_LEDGER = LedgerFlowSpec(
    id="wall-power",
    title="The monitor's wall draw, by where it goes",
    unit="W",
    rows=[
        LedgerRowSpec(source=WALL, sink="Monitor itself", field="monitorWatts"),
        LedgerRowSpec(source=WALL, sink="Laptop on USB-C", field="pdWattsToLaptop"),
        LedgerRowSpec(source=WALL, sink="Downstream ports", field="downstreamWatts"),
    ],
    totals=[LedgerTotalSpec(node=WALL, side="source", field="wallWatts")],
    note="The 90 W contract and the 205 W maximum are Dell's figures. The draw on each step is illustrative.",
)

CHARTS = [
    ChartSpec(
        fields=["monitorWatts", "pdWattsToLaptop", "downstreamWatts"],
        kind="stack",
        total="wallWatts",
        unit="W",
        title="Wall draw on each step",
        labels=["monitor itself", "laptop on USB-C", "downstream ports"],
    ),
    ChartSpec(
        fields=["callDevices", "cfCallDevices"],
        title="Monitor devices the call is using",
        labels=[
            "monitor devices the call is using",
            "the same call with a webcam and headset on the laptop itself",
        ],
    ),
    ChartSpec(fields=["reselectPending"], labels=["devices back on the laptop, waiting to be reselected"]),
    ChartSpec(fields=["callDevicesLost"], labels=["devices the call has lost so far"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="devicesSplit",
        label="devices split between computers",
        meaning="a built-in device stayed on one computer while the hub moved to the other",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[POWER_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="one computer loses five devices and the other finds them",
    ),
)
