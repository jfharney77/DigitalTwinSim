"""What the shared chart components draw for DellPowerEdgeT160.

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
DC = "Supply, DC side"
DOWN = "Hours down"

HERO_COUNTERS = [
    HeroCounterSpec(
        field="exposedSinglePoints",
        label="Single points of failure",
        expected=2,
        meaning=(
            "a part other than the one supply and the one processor is "
            "running with no spare"
        ),
        counterfactual_field="exposedOneDrive",
        counterfactual_label="one drive, no RAID",
    ),
]

WALL_LEDGER = LedgerFlowSpec(
    id="wall",
    title="What the wall supplies, and what the one supply loses",
    unit="W",
    rows=[
        LedgerRowSpec(source=WALL, sink="Delivered as DC", field="dcWatts"),
        LedgerRowSpec(source=WALL, sink="Lost in conversion", field="conversionLossWatts"),
    ],
    totals=[LedgerTotalSpec(node=WALL, side="source", field="wallWatts")],
    note=(
        "The loss is the DC load divided by Dell's efficiency target at that "
        "load, less the load. Loads are illustrative."
    ),
)

DC_LEDGER = LedgerFlowSpec(
    id="dc",
    title="What the DC power is spent on",
    unit="W",
    rows=[
        LedgerRowSpec(source=DC, sink="Processor, memory, board", field="hostWatts"),
        LedgerRowSpec(source=DC, sink="Drives and fan", field="peripheralWatts"),
        # Last, not first: on most steps it is the thinnest band, and the
        # shared layout clips the label of a thin band at the top edge.
        LedgerRowSpec(source=DC, sink="Standby rail (iDRAC)", field="standbyWatts"),
    ],
    totals=[LedgerTotalSpec(node=DC, side="source", field="dcWatts")],
)

DOWNTIME_LEDGER = LedgerFlowSpec(
    id="downtime",
    title="Hours without the server so far this year",
    unit="h",
    rows=[
        LedgerRowSpec(source=DOWN, sink="Unplanned: the supply", field="unplannedDowntimeHours"),
        LedgerRowSpec(source=DOWN, sink="Planned: the drive swap", field="plannedDowntimeHours"),
    ],
    totals=[LedgerTotalSpec(node=DOWN, side="source", field="downtimeHours")],
    note="Hours are illustrative. The planned half hour is the part that had a spare.",
)

CHARTS = [
    ChartSpec(fields=["downtimeHours"], unit="h", labels=["hours of downtime so far"]),
    ChartSpec(fields=["exposedSinglePoints"], labels=["parts with no spare"]),
    ChartSpec(
        fields=["dcWatts", "conversionLossWatts"],
        kind="stack",
        total="wallWatts",
        unit="W",
        title="Wall power: delivered and lost",
        labels=["delivered as DC", "lost in the supply"],
    ),
    ChartSpec(fields=["kwhPerYear"], unit="kWh", labels=["this draw held for a year"]),
    ChartSpec(fields=["ambientHeadroomC"], unit="°C", labels=["headroom under the ambient class"]),
    ChartSpec(fields=["roomTempC"], unit="°C", labels=["air the server breathes"]),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[WALL_LEDGER, DC_LEDGER, DOWNTIME_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(longest_reason=(
        "office hours, which is most of what a year is; the wait for the "
        "replacement supply is the next longest"
    )),
)
