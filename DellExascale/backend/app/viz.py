"""What the shared chart components draw for DellExascale.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds them to the
trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    TimelineSpec,
    Viz,
)

CHARTS = [
    ChartSpec(fields=["throughputGbps"], unit="Gb/s", labels=["aggregate throughput"]),
    ChartSpec(fields=["dataServersStreaming"], unit="servers", labels=["data servers streaming at once"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec(
    longest_reason="the checkpoint burst, held longest on screen; its bar is dwell, not seconds",
))
