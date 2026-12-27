"""What the shared chart components draw for DellPowerEdgeXE9712.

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
    ChartSpec(fields=["powerWatts"], unit="W", labels=["rack power"]),
    ChartSpec(fields=["gpuTempC"], unit="°C", labels=["GPU temperature"]),
    ChartSpec(fields=["branchesVerified"], unit="branches", labels=["coolant branches verified"]),
    ChartSpec(fields=["gpusPowered"], unit="GPUs", labels=["GPUs powered"]),
    ChartSpec(fields=["gpusInDomain"], unit="GPUs", labels=["GPUs in the NVLink domain"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
