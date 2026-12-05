"""What the shared chart components draw for DellPowerStore.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The power-on trace carries two per-step series and no ledger that sums, so
only charts and the timeline are declared."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    TimelineSpec,
    Viz,
)

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["appliance power"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
    ChartSpec(fields=["elapsedSeconds"], unit="s", labels=["time since AC power"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
