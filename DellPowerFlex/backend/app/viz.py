"""What the shared chart components draw for DellPowerFlex.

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
    ChartSpec(fields=["iopsThousands"], unit="k IOPS", labels=["I/O served"]),
    ChartSpec(fields=["protectedPercent"], unit="%", labels=["data fully protected"]),
    ChartSpec(fields=["nodesOnline"], unit="nodes", labels=["nodes online"]),
    ChartSpec(fields=["rebuildParticipants"], unit="nodes", labels=["nodes rebuilding at once"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
