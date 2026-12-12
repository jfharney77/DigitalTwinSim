"""What the shared chart components draw for DellPowerEdgeR7615.

Declarations only (``twinkit.viz``): the label's bandwidth split into what
runs and what the processor never uses, and the per-core share."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        kind="stack",
        fields=["peakBandwidthGbs", "bandwidthLostToLabelGbs"],
        total="labelBandwidthGbs",
        unit="GB/s",
        title="Peak memory bandwidth: what runs, and what the label promises on top",
        labels=["runs (12 x 4800 MT/s x 8 B)", "on the label only"],
    ),
    ChartSpec(fields=["perCoreGbs"], unit="GB/s", labels=["peak per core"]),
    ChartSpec(fields=["gpus"], labels=["double-width GPUs tried"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "The 6400 MT/s upgrade is the beat the twin lingers on: the label rises "
        "and nothing else does (the times are illustrative)."
    ),
)

VIZ = Viz(charts=CHARTS, timeline=TIMELINE)
