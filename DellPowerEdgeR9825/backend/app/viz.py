"""What the shared chart components draw for DellPowerEdgeR9825.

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

WORKLOADS = "Workloads"

WORKLOAD_LEDGER = LedgerFlowSpec(
    id="workloads",
    title="Every workload is on the old row or on the R9825, and none is stranded",
    unit="workloads",
    rows=[
        LedgerRowSpec(source=WORKLOADS, sink="Old row", field="workloadsOnOld"),
        LedgerRowSpec(source=WORKLOADS, sink="R9825", field="workloadsOnNew"),
        LedgerRowSpec(source=WORKLOADS, sink="Stranded", field="workloadsStranded"),
    ],
    totals=[LedgerTotalSpec(node=WORKLOADS, side="source", field="workloadsTotal")],
)

CHARTS = [
    ChartSpec(
        fields=["oldWatts", "newWatts"],
        kind="stack",
        total="totalWatts",
        unit="W",
        title="Power drawn, by who draws it",
        labels=["the old row", "the R9825"],
    ),
    ChartSpec(fields=["oldServersPowered"], unit="servers", labels=["old servers still powered"]),
    ChartSpec(fields=["coresCommittedNew"], unit="cores", labels=["R9825 cores committed"]),
    ChartSpec(fields=["plannedRestarts"], unit="restarts", labels=["planned restarts so far"]),
    ChartSpec(fields=["rackUnitsOccupied"], unit="U", labels=["rack units occupied"]),
]

VIZ = Viz(ledgers=[WORKLOAD_LEDGER], charts=CHARTS, timeline=TimelineSpec())
