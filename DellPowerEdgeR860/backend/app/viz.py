"""What the shared chart components draw for DellPowerEdgeR860.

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

OFFERED = "Supplies present"
DEMAND = "The build"

OFFERED_LEDGER = LedgerFlowSpec(
    id="offered",
    title="What the supplies present can give goes to the build or stays spare",
    unit="W",
    rows=[
        LedgerRowSpec(source=OFFERED, sink="Carrying the build", field="carriedWatts"),
        LedgerRowSpec(source=OFFERED, sink="Spare", field="spareWatts"),
    ],
    totals=[LedgerTotalSpec(node=OFFERED, side="source", field="offeredWatts")],
    note="DC watts at the supplies' outputs, at the feed's voltage.",
)

DEMAND_LEDGER = LedgerFlowSpec(
    id="demand",
    title="What the build asks for is carried or goes unsupplied",
    unit="W",
    rows=[
        LedgerRowSpec(source=DEMAND, sink="Carried", field="carriedWatts"),
        LedgerRowSpec(source=DEMAND, sink="Shortfall", field="shortfallWatts"),
    ],
    totals=[LedgerTotalSpec(node=DEMAND, side="source", field="demandWatts")],
    note="Zero until the build runs. The twin does not say what the server does about a shortfall.",
)

CHARTS = [
    ChartSpec(
        fields=["carriedWatts", "spareWatts"],
        kind="stack",
        total="offeredWatts",
        unit="W",
        title="Output of the supplies present, by use",
        labels=["carrying the build", "spare"],
    ),
    ChartSpec(fields=["singleSupplyWatts"], unit="W", labels=["one supply's output at this voltage"]),
    ChartSpec(fields=["buildWatts"], unit="W", labels=["the build (processor TDP plus estimates)"]),
    ChartSpec(fields=["shortfallWatts"], unit="W", labels=["shortfall"]),
    ChartSpec(fields=["suppliesPresent"], unit="supplies", labels=["supplies present"]),
]

VIZ = Viz(
    ledgers=[OFFERED_LEDGER, DEMAND_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="every step has the same playback dwell; no duration is published",
    ),
)
