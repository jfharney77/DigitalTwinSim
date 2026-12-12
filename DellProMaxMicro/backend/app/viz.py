"""What the shared chart components draw for DellProMaxMicro.

Declarations only: every value is read from the trace by field name, and
``tests/test_viz.py`` holds them to the trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

SOURCE = "Adapter"

LEDGER = LedgerFlowSpec(
    id="ledger",
    title="What the adapter delivers is what the six loads draw",
    unit="W",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="Processor", field="cpuWatts"),
        LedgerRowSpec(source=SOURCE, sink="Card", field="gpuWatts"),
        LedgerRowSpec(source=SOURCE, sink="Memory", field="memoryWatts"),
        LedgerRowSpec(source=SOURCE, sink="Storage", field="storageWatts"),
        LedgerRowSpec(source=SOURCE, sink="Platform", field="platformWatts"),
        LedgerRowSpec(source=SOURCE, sink="Ports", field="portsWatts"),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="systemWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["cpuWatts", "gpuWatts", "memoryWatts", "storageWatts", "platformWatts", "portsWatts"],
        kind="stack",
        total="systemWatts",
        unit="W",
        title="Adapter draw, by load",
        labels=["processor", "card", "memory", "storage", "platform", "ports"],
    ),
    ChartSpec(fields=["overBudgetWatts"], unit="W", labels=["asked beyond the adapter"]),
    ChartSpec(fields=["cpuGivenBackWatts"], unit="W", labels=["processor watts given back"]),
    ChartSpec(fields=["cpuHeatCutWatts"], unit="W", labels=["processor watts cut by heat"]),
    ChartSpec(fields=["cpuC"], unit="°C", labels=["processor temperature"]),
    ChartSpec(fields=["gpuC"], unit="°C", labels=["card temperature"]),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["adapter headroom"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
