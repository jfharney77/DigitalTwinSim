"""What the shared chart components draw for DellPowerEdgeXE8545.

Declarations only (``twinkit.viz``): the hall's inlet against each build's
ceiling."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["inletC", "ceiling40C", "ceiling80C"], unit="°C",
              title="Hall inlet against each build's ceiling",
              labels=["hall inlet", "40 GB build's ceiling", "80 GB build's ceiling"]),
]

TIMELINE = TimelineSpec(
    longest_reason="The hall warms over the afternoon; the times are illustrative.",
)

VIZ = Viz(charts=CHARTS, timeline=TIMELINE)
