"""What the shared chart components draw for DellPowerScaleAzure.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["replicatedPercent"], unit="%", labels=["replicated to Azure"]),
    ChartSpec(fields=["transferredTb"], unit="TB", labels=["sent over the link"]),
    ChartSpec(fields=["linkGbps"], unit="Gb/s", labels=["link rate"]),
    ChartSpec(fields=["rawCapacityTib"], unit="TiB", labels=["raw capacity in Azure"]),
    ChartSpec(fields=["formatConversions"], unit="conversions", labels=["format conversions"]),
    ChartSpec(fields=["dellHardwareInAzure"], unit="machines", labels=["Dell hardware in Azure"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())

FAILOVER_VIZ = Viz(charts=[
    ChartSpec(fields=["writableSides"], unit="sides", labels=["sides taking writes"]),
    ChartSpec(fields=["returnedTb"], unit="TB", labels=["to send home"]),
    ChartSpec(fields=["egressUsd"], unit="USD", labels=["egress charge"]),
    ChartSpec(fields=["linkGbps"], unit="Gb/s", labels=["link rate"]),
], timeline=TimelineSpec())
