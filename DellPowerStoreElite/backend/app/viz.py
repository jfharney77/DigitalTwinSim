"""What the shared chart components draw for DellPowerStoreElite.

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
    ChartSpec(fields=["effectiveTb"], unit="TB", labels=["effective capacity"]),
    ChartSpec(fields=["generationsInCluster"], unit="", labels=["hardware generations in the cluster"]),
    ChartSpec(fields=["downtimeSeconds"], unit="s", labels=["downtime"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
