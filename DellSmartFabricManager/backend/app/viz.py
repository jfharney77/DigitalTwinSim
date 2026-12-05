"""What the shared chart components draw for DellSmartFabricManager.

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
    ChartSpec(fields=["operatorInputs"], unit="values", labels=["values the operator entered"]),
    ChartSpec(fields=["configLinesDerived"], unit="lines", labels=["configuration lines derived"]),
    ChartSpec(fields=["configLinesPushed"], unit="lines", labels=["configuration lines pushed"]),
    ChartSpec(fields=["switchesDiscovered"], unit="switches", labels=["switches discovered"]),
    ChartSpec(fields=["linksActuallyMiscabled"], unit="links", labels=["links cabled wrong"]),
    ChartSpec(fields=["linksCarryingTraffic"], unit="links", labels=["links carrying traffic"]),
    ChartSpec(fields=["cablesMovedByHand"], unit="cables", labels=["cables moved by hand"]),
    ChartSpec(fields=["switchesConfiguredByHand"], unit="", labels=["switches configured by hand"]),
    ChartSpec(fields=["miscabledLinksCarryingTraffic"], unit="", labels=["miscabled links carrying traffic"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
