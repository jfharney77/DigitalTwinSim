"""What the shared chart components draw for DellPowerEdgeT560.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

WALL = "Wall socket"
DC = "Supplies, DC side"

WALL_LEDGER = LedgerFlowSpec(
    id="wall",
    title="One wall socket feeds both supplies",
    unit="W",
    rows=[
        LedgerRowSpec(source=WALL, sink="Supply A", field="supplyAWatts"),
        LedgerRowSpec(source=WALL, sink="Supply B", field="supplyBWatts"),
    ],
    totals=[LedgerTotalSpec(node=WALL, side="source", field="wallWatts")],
    note="With one cord pulled, the other supply carries the whole load.",
)

DC_LEDGER = LedgerFlowSpec(
    id="dc",
    title="What the DC power is spent on",
    unit="W",
    rows=[
        LedgerRowSpec(source=DC, sink="Processors and memory", field="hostWatts"),
        LedgerRowSpec(source=DC, sink="Drives, fans and cards", field="peripheralWatts"),
        # Last, not first: on most steps it is the thinnest band, and the
        # shared layout clips the label of a thin band at the top edge.
        LedgerRowSpec(source=DC, sink="Standby rail (iDRAC)", field="standbyWatts"),
    ],
    totals=[LedgerTotalSpec(node=DC, side="source", field="dcWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["supplyAWatts", "supplyBWatts"],
        kind="stack",
        total="wallWatts",
        unit="W",
        title="Wall power, by the supply that carries it",
        labels=["supply A", "supply B"],
    ),
    ChartSpec(fields=["wallAmps"], unit="A", labels=["current from the wall socket"]),
    ChartSpec(fields=["circuitHeadroomAmps"], unit="A", labels=["headroom left on the circuit"]),
    ChartSpec(fields=["roomHeatWatts"], unit="W", labels=["heat into the room"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
    ChartSpec(fields=["roomTempC"], unit="°C", labels=["room temperature"]),
]

VIZ = Viz(ledgers=[WALL_LEDGER, DC_LEDGER], charts=CHARTS, timeline=TimelineSpec())
