"""What the shared chart components draw for DellCloudIQ.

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
    ChartSpec(fields=["healthScore"], unit="points", labels=["Health Score"]),
    ChartSpec(fields=["dataPoints"], unit="points", labels=["telemetry points analyzed"]),
    ChartSpec(fields=["progressPercent"], unit="%", labels=["pipeline progress"]),
    ChartSpec(fields=["backlogPoints"], unit="points", labels=["points buffered at the collector"]),
    ChartSpec(fields=["minutesWithoutData"], unit="min", labels=["minutes with no new data"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
