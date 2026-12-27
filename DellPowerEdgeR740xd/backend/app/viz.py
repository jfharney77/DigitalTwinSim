"""What the shared chart components draw for DellPowerEdgeR740xd: fields of the trace, no numbers."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
