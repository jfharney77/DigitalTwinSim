"""What the shared chart components draw for this trace (``twinkit.viz``).
Declarations only: every value is read from the trace by field name."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["driveSideGbps"], unit="GB/s", labels=["the drives could read"]),
    ChartSpec(fields=["driveReadGbps"], unit="GB/s", labels=["being read off the drives"]),
    ChartSpec(fields=["pcieGbps"], unit="GB/s", labels=["crossing the drive links"]),
    ChartSpec(fields=["wireGbps"], unit="GB/s", labels=["on the network"]),
    ChartSpec(fields=["rebuildGbpsOnWire"], unit="GB/s", labels=["rebuild traffic on the network"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())

INGEST_VIZ = Viz(charts=[
    ChartSpec(fields=["clientWriteGbps"], unit="GB/s", labels=["clients write"]),
    ChartSpec(fields=["wireInGbps"], unit="GB/s", labels=["into the node, client network"]),
    ChartSpec(fields=["wireOutGbps"], unit="GB/s", labels=["out of the node, client network"]),
    ChartSpec(fields=["replicaGbps"], unit="GB/s", labels=["peers' copies received"]),
    ChartSpec(fields=["driveWriteGbps"], unit="GB/s", labels=["written to the drives"]),
], timeline=TimelineSpec())
