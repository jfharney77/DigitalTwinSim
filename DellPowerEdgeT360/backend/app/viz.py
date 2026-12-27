"""What the shared chart components draw for DellPowerEdgeT360.

Declarations only: every value is read from the trace by field name, and
``tests/test_viz.py`` holds the ledger to its total on every step."""

from __future__ import annotations

from twinkit.viz import ChartSpec, LedgerFlowSpec, LedgerRowSpec, LedgerTotalSpec, TimelineSpec, Viz

CIRCUIT = "A 15 A circuit, continuous"

SOCKET_LEDGER = LedgerFlowSpec(
    id="socket",
    title="Amperes at the office socket",
    unit="A",
    rows=[
        LedgerRowSpec(source=CIRCUIT, sink="The supply's maximum input", field="supplyMaxAmps"),
        LedgerRowSpec(source=CIRCUIT, sink="Left on the circuit", field="socketHeadroomAmps"),
    ],
    totals=[LedgerTotalSpec(node=CIRCUIT, side="source", field="socketLimitAmps")],
    note="Dell's maximum input current for one supply; the redundant pair is sized to one.",
)

CHARTS = [
    ChartSpec(fields=["roomsRuledOut"], unit="rooms", labels=["rooms ruled out"]),
    ChartSpec(fields=["supplyMaxAmps"], unit="A", labels=["supply's maximum input"]),
    ChartSpec(fields=["cardWatts"], unit="W", labels=["graphics card"]),
]

VIZ = Viz(ledgers=[SOCKET_LEDGER], charts=CHARTS, timeline=TimelineSpec())
