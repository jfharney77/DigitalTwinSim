"""What the shared chart components draw for DellXPS14.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds them to the
trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

SOURCE = "Battery"

LEDGER = LedgerFlowSpec(
    id="power",
    title="Everything the battery supplies goes to the processor package or the rest of the platform",
    unit="W",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="Processor package", field="packageWatts"),
        LedgerRowSpec(source=SOURCE, sink="Rest of the platform", field="platformWatts"),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="systemWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["packageWatts", "platformWatts"],
        kind="stack",
        total="systemWatts",
        unit="W",
        title="System power, by what draws it",
        labels=["processor package", "rest of the platform"],
    ),
    ChartSpec(fields=["batteryWhRemaining"], unit="Wh", labels=["battery charge remaining"]),
    ChartSpec(fields=["pCoresAwake"], unit="cores", labels=["performance cores awake"]),
    ChartSpec(fields=["eCoresAwake"], unit="cores", labels=["efficiency cores awake"]),
    ChartSpec(fields=["lpCoresAwake"], unit="cores", labels=["low-power cores awake"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
