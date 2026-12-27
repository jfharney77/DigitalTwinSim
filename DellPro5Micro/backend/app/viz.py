"""What the shared chart components draw for DellPro5Micro.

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

ADAPTER = "Adapter rating"

BUDGET_LEDGER = LedgerFlowSpec(
    id="budget",
    title="The adapter's rating, by what draws on it and what is left",
    unit="W",
    rows=[
        LedgerRowSpec(source=ADAPTER, sink="Processor package", field="packageWatts"),
        LedgerRowSpec(source=ADAPTER, sink="Memory", field="memoryWatts"),
        LedgerRowSpec(source=ADAPTER, sink="Storage", field="storageWatts"),
        LedgerRowSpec(source=ADAPTER, sink="Platform", field="platformWatts"),
        LedgerRowSpec(source=ADAPTER, sink="USB ports", field="portsWatts"),
        LedgerRowSpec(source=ADAPTER, sink="Headroom", field="headroomWatts"),
    ],
    totals=[LedgerTotalSpec(node=ADAPTER, side="source", field="adapterRatingWatts")],
    note="Only the rating is Dell's figure. The draw in each column is illustrative.",
)

CHARTS = [
    ChartSpec(
        fields=["packageWatts", "memoryWatts", "storageWatts", "platformWatts", "portsWatts"],
        kind="stack",
        total="systemWatts",
        unit="W",
        title="Draw on the adapter, by column of the ledger",
        labels=["processor package", "memory", "storage", "platform", "USB ports"],
    ),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["headroom under the rating"]),
    ChartSpec(fields=["wallWatts"], unit="W", labels=["drawn from the wall"]),
    ChartSpec(fields=["chassisHeatWatts"], unit="W", labels=["heat the blower removes"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["blower duty"]),
    ChartSpec(fields=["performancePercent"], unit="%", labels=["throughput against the first pass"]),
    ChartSpec(fields=["overBudgetWatts"], unit="W", labels=["over budget"]),
]

VIZ = Viz(ledgers=[BUDGET_LEDGER], charts=CHARTS, timeline=TimelineSpec())
