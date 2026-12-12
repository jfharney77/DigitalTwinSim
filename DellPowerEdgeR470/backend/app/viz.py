"""What the shared chart components draw for DellPowerEdgeR470."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["tdpW"], unit="W", labels=["processor TDP"]),
    ChartSpec(fields=["headroomW"], unit="W", labels=["watts to spare (negative: over) against the binding limit"]),
]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(longest_reason="The same processor and fans, a different front cage: not supported."),
)
