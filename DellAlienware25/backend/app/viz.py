"""What the shared chart components draw for DellAlienware25: every value is
read from the trace by the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["requestedClockMhz", "portCeilingMhz"],
        unit="MHz",
        title="The pixel clock asked for against the port's ceiling (estimated timings)",
        labels=["pixel clock asked for", "port ceiling"],
    ),
    ChartSpec(fields=["refreshHzDelivered"], unit="Hz", labels=["refresh rate delivered"]),
    ChartSpec(
        fields=["midScreenMs"],
        unit="ms",
        labels=["time to draw the top half of the screen (0: no picture)"],
    ),
    ChartSpec(fields=["wallWatts"], unit="W", labels=["wall draw"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
