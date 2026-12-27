"""What the shared chart components draw. Declarations only; every value is
read from the trace by field name (``tests/test_viz.py``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec, LedgerFlowSpec, LedgerRowSpec, LedgerTotalSpec, TimelineSpec, Viz,
)

SOURCE = "Two channels"

LEDGER = LedgerFlowSpec(
    id="bandwidth",
    title="Every GB/s the processor could read is in a module or left on the table",
    unit="GB/s",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="Installed modules", field="peakGbps"),
        LedgerRowSpec(
            source=SOURCE, sink="Left on the table",
            field="bandwidthLeftOnTheTableGbps",
        ),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="maxGbps")],
)

CHARTS = [
    ChartSpec(
        fields=["peakGbps", "bandwidthLeftOnTheTableGbps"], kind="stack",
        total="maxGbps", unit="GB/s",
        title="Peak memory bandwidth: installed and left on the table",
        labels=["installed", "left on the table"],
    ),
    ChartSpec(
        fields=["attainableGflops"], unit="GFLOP/s",
        labels=["what the pass can get on this layout (estimate)"],
    ),
    ChartSpec(
        fields=["ridgeFlopPerByte"], unit="FLOP/B",
        labels=["ridge point (estimate)"],
    ),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
