"""What the shared chart components draw for DellUltraSharp326K: every value
is read from the trace by the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["pixelsPerDegree", "ppdFourK", "ppdFiftyTwo"],
        unit="px/deg",
        title="Pixels per degree from the chair (60 is the 20/20 line)",
        labels=["this 6K panel", "32-inch 4K panel", "52-inch 6K panel"],
    ),
    ChartSpec(fields=["viewerDistanceMm"], unit="mm", labels=["eye to panel"]),
    ChartSpec(
        fields=["streamGbps", "linkGbps"],
        unit="Gb/s",
        title="What the picture needs uncompressed against what the link carries",
        labels=["picture, uncompressed", "link"],
    ),
    ChartSpec(fields=["wallWatts"], unit="W", labels=["wall draw (Dell's on mode)"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
