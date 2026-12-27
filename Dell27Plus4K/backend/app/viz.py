"""What the shared chart components draw for Dell27Plus4K: every value is read
from the trace by the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["gbpsNeeded", "linkGbps"],
        unit="Gb/s",
        title="What is asked against what the link carries (0: none, or not published)",
        labels=["stream asked for or sent", "link payload"],
    ),
    ChartSpec(fields=["refreshHzDelivered"], unit="Hz", labels=["refresh rate delivered"]),
    ChartSpec(
        fields=["colourDepthBitsDelivered"],
        unit="bits",
        labels=["bits per colour delivered (0: no picture, or not established)"],
    ),
    ChartSpec(fields=["wallWatts"], unit="W", labels=["wall draw"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
