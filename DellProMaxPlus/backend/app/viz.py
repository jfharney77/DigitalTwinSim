"""What the shared chart components draw for DellProMaxPlus.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["weightsResidentGb"], unit="GB", labels=["weights resident on the card"]),
    ChartSpec(fields=["linkGbps"], unit="Gb/s", labels=["PCIe traffic"]),
    ChartSpec(fields=["tokensPerSecond"], unit="tok/s", labels=["generation rate"]),
    ChartSpec(fields=["npuWatts"], unit="W", labels=["card power"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
