"""What the shared chart components draw. Declarations only; every value is
read from the trace by field name (``tests/test_viz.py``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec, LedgerFlowSpec, LedgerRowSpec, LedgerTotalSpec, TimelineSpec, Viz,
)

SOURCE = "Wall"

LEDGER = LedgerFlowSpec(
    id="cart",
    title="Every watt at the wall goes into a pack or is lost on the way (estimated efficiencies)",
    unit="W",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="Into the packs", field="packInW"),
        LedgerRowSpec(source=SOURCE, sink="Lost in the adapters", field="adapterLossW"),
        LedgerRowSpec(source=SOURCE, sink="Lost in charging", field="chargeLossW"),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="cartWallW")],
)

CHARTS = [
    ChartSpec(fields=["packPct"], unit="%", labels=["one pack's charge"]),
    ChartSpec(
        fields=["cartPeakW", "cartLimitW", "breakerW"], unit="W",
        title="The cart at the wall",
        labels=["cart draw, highest minute", "80% of the circuit", "breaker rating"],
    ),
    ChartSpec(fields=["systemWatts"], unit="W", labels=["one laptop's draw (estimate)"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
