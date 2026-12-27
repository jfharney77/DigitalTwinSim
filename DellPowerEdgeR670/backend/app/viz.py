"""What the shared chart components draw for DellPowerEdgeR670.

Declarations only (``twinkit.viz``): every value is read from the trace by
field name."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["lanesDemand"], labels=["PCIe lanes the order asks for"]),
    ChartSpec(
        fields=["servedGbps", "crossSocketGbps"],
        unit="GB/s",
        labels=["served to the network (ceiling)", "of which crosses UPI"],
    ),
]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The read runs: the network is the ceiling and half the bytes cross between the processors.",
    ),
)
