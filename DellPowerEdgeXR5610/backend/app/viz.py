"""What the shared chart components draw for DellPowerEdgeXR5610.

Declarations only (``twinkit.viz``): every value is read from the trace by
field name."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["ambientC", "ceilingC", "otherCeilingC"],
        unit="°C",
        labels=["cabinet inlet", "this chassis's line", "the other chassis's line"],
    ),
    ChartSpec(
        fields=["partsRunningAboveTheirLine", "otherChassisPartsAboveTheirLine"],
        labels=["parts above their line, this chassis", "the same build in the other chassis"],
    ),
    ChartSpec(fields=["headroomC"], unit="°C", labels=["headroom to the line"]),
]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The chassis is chosen: the step that fixes the build's line for good.",
    ),
)
