"""What the shared chart components draw for DellPowerScale.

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
    ChartSpec(fields=["capacityTb"], unit="TB", labels=["cluster capacity"]),
    ChartSpec(fields=["usedPercent"], unit="%", labels=["capacity used"]),
    ChartSpec(fields=["nodes"], unit="nodes", labels=["nodes"]),
    ChartSpec(fields=["namespaces"], unit="", labels=["namespaces"]),
    ChartSpec(fields=["migrationsRequired"], unit="", labels=["migrations required"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
