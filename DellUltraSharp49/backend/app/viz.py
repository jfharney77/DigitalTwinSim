"""What the shared chart components draw for DellUltraSharp49: every value is read
from the trace by the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["gbpsDelivered", "dpGbps"],
        unit="Gb/s",
        title="The picture sent against what the DisplayPort lanes carry (0: no picture)",
        labels=["picture sent", "lanes' capacity"],
    ),
    ChartSpec(
        fields=["ethernetUsableGbps"],
        unit="Gb/s",
        labels=["network port, usable (about 0.3 on USB 2.0 is an estimate)"],
    ),
    ChartSpec(fields=["refreshHz"], unit="Hz", labels=["refresh rate delivered"]),
    ChartSpec(fields=["cableTradeOffs"], unit="", labels=["of 60 Hz, 10-bit colour and a USB 3 hub: how many given up"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
