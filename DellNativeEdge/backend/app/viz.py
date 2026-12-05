"""What the shared chart components draw for DellNativeEdge.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The onboarding trace carries counters and no ledger that sums, so only
charts and the timeline are declared."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    TimelineSpec,
    Viz,
)

CHARTS = [
    ChartSpec(fields=["endpointsOnline"], unit="endpoints", labels=["endpoints online"]),
    ChartSpec(fields=["operatorActions"], unit="actions", labels=["operator actions"]),
    ChartSpec(fields=["progressPercent"], unit="%", labels=["onboarding progress"]),
    ChartSpec(fields=["elapsedSeconds"], unit="s", labels=["time since the crate was opened"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
