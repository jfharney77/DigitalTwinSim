"""What the shared chart components draw for DellUltraSharp34: every value
is read from the trace by the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["reservedGbps", "linkGbps"],
        unit="Gb/s",
        title="What the pictures reserve against what the cable carries",
        labels=["reserved for pictures", "cable"],
    ),
    ChartSpec(
        fields=["hubAskedGbps", "hubDeliveredGbps"],
        unit="Gb/s",
        title="What the hub asks for and what it gets",
        labels=["hub asks", "hub gets"],
    ),
    ChartSpec(fields=["panelAHz", "panelBHz"], unit="Hz", labels=["first monitor", "second monitor"]),
    ChartSpec(fields=["cablesToLaptop"], unit="", labels=["cables on the laptop"]),
    ChartSpec(fields=["wallAtLeastW"], unit="W", labels=["first monitor from the wall, at least"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
