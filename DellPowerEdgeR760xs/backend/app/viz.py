"""What the shared chart components draw for DellPowerEdgeR760xs.

Declarations only (``twinkit.viz``): each build's room limit and what the
best single change would make it."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["limitC", "bestChangeC"], unit="°C",
              title="Room limit, and after the best single change (0 = not allowed)",
              labels=["room limit", "after the best single change"]),
]

TIMELINE = TimelineSpec(
    longest_reason="Each build's verdict is the beat the twin lingers on (the times are illustrative).",
)

VIZ = Viz(charts=CHARTS, timeline=TIMELINE)
