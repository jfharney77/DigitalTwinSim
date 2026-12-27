"""What the shared chart components draw for DellPowerEdgeM9825.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``).

The rack's claim is that a core is online only if it is paid for twice, in
watts from the power shelves and in coolant through the cold plates. The two
ledgers are those two budgets: where the shelves' capacity goes, and where
the IT load's heat goes."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

SHELVES = "Power shelves"
LOAD = "IT load"

POWER_LEDGER = LedgerFlowSpec(
    id="power",
    title="The shelves' capacity is spent on the IT load or kept as headroom",
    unit="W",
    rows=[
        LedgerRowSpec(source=SHELVES, sink="IT load", field="itWatts"),
        LedgerRowSpec(source=SHELVES, sink="Headroom", field="shelfHeadroomWatts"),
    ],
    totals=[LedgerTotalSpec(node=SHELVES, side="source", field="shelfCapacityWatts")],
)

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Every watt of IT load leaves as heat, in liquid or in air",
    unit="W",
    rows=[
        LedgerRowSpec(source=LOAD, sink="Cold plates (liquid)", field="liquidWatts"),
        LedgerRowSpec(source=LOAD, sink="Rear-door air", field="airWatts"),
    ],
    totals=[LedgerTotalSpec(node=LOAD, side="source", field="itWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["liquidWatts", "airWatts"],
        kind="stack",
        total="itWatts",
        unit="W",
        title="IT load, by where its heat goes",
        labels=["to the cold plates", "to the air"],
    ),
    ChartSpec(fields=["shelfHeadroomWatts"], unit="W", labels=["shelf headroom"]),
    ChartSpec(fields=["coolantRiseC"], unit="°C", labels=["coolant temperature rise"]),
    ChartSpec(fields=["flowLpm"], unit="L/min", labels=["coolant flow"]),
    ChartSpec(fields=["coresOnline"], unit="cores", labels=["cores online"]),
]

VIZ = Viz(ledgers=[POWER_LEDGER, HEAT_LEDGER], charts=CHARTS, timeline=TimelineSpec())
