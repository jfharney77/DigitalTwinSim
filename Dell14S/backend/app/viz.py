"""What the shared chart components draw. Declarations only; every value is
read from the trace by field name (``tests/test_viz.py``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec, LedgerFlowSpec, LedgerRowSpec, LedgerTotalSpec, TimelineSpec, Viz,
)

SOURCE = "Battery"

LEDGER = LedgerFlowSpec(
    id="power",
    title="Every watt goes to the panel or to the rest of the laptop",
    unit="W",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="Panel (estimate)", field="panelWatts"),
        LedgerRowSpec(source=SOURCE, sink="Platform", field="platformWatts"),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="systemWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["panelWatts", "platformWatts"], kind="stack", total="systemWatts",
        unit="W", title="System power: panel and platform",
        labels=["panel (estimate)", "platform"],
    ),
    ChartSpec(fields=["batteryWhRemaining"], unit="Wh", labels=["battery charge remaining"]),
    ChartSpec(fields=["drawnWh"], unit="Wh", labels=["drawn since unplugging"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
