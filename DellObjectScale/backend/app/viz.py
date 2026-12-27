"""What the shared chart components draw for DellObjectScale.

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
    ChartSpec(fields=["objects"], unit="objects", labels=["objects in the bucket"]),
    ChartSpec(fields=["lookupsPerKey"], unit="lookups", labels=["index lookups for this key"]),
    ChartSpec(fields=["treeLookupsPerKey"], unit="lookups", labels=["lookups a directory tree would need"]),
    ChartSpec(fields=["keysEnumerated"], unit="keys", labels=["keys read by the listing"]),
    ChartSpec(fields=["keysReturned"], unit="keys", labels=["keys returned by the search"]),
    ChartSpec(fields=["fragmentsStored"], unit="fragments", labels=["erasure-coded fragments stored"]),
    ChartSpec(fields=["fragmentsMoved"], unit="fragments", labels=["fragments moved by the rebalance"]),
    ChartSpec(fields=["nodes"], unit="nodes", labels=["nodes"]),
    ChartSpec(fields=["directories"], unit="", labels=["directories"]),
    ChartSpec(fields=["keysChanged"], unit="keys", labels=["keys changed by the rebalance"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
