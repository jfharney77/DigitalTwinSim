"""What the shared chart components draw for DellPowerEdgeR6615: capacity
against a ceiling that stops moving. Declarations only (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["capacityGb"], unit="GB", labels=["capacity"]),
    ChartSpec(fields=["ceilingGbs"], unit="GB/s", labels=["bandwidth ceiling"]),
    ChartSpec(fields=["perCoreGbs"], unit="GB/s", labels=["ceiling per core"]),
]
GROW_CHARTS = [*CHARTS[:2], ChartSpec(fields=["modulesRemoved"], labels=["modules taken out"])]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(longest_reason="The largest modules are the step to stop on: sixteen times the capacity, the same ceiling."),
)
GROW_VIZ = Viz(
    charts=GROW_CHARTS,
    timeline=TimelineSpec(longest_reason="The longest step is the price of the choice: modules discarded, or channels left idle."),
)
