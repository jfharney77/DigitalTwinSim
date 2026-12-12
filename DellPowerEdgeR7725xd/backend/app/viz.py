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
