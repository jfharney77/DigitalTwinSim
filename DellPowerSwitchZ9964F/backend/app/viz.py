"""What the shared chart components draw for DellPowerSwitchZ9964F.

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
    ChartSpec(fields=["endpointsReachable"], unit="ports", labels=["endpoints reachable"]),
    ChartSpec(fields=["switchesUsed"], unit="switches", labels=["switches, 512-port build"]),
    ChartSpec(fields=["cfSwitches"], unit="switches", labels=["switches, 256-port build"]),
    ChartSpec(fields=["opticsUsed"], unit="optics", labels=["optics, 512-port build"]),
    ChartSpec(fields=["cfOptics"], unit="optics", labels=["optics, 256-port build"]),
    ChartSpec(fields=["fabricMaxKw"], unit="kW", labels=["fabric maximum power, 512-port build"]),
    ChartSpec(fields=["cfFabricMaxKw"], unit="kW", labels=["fabric maximum power, 256-port build"]),
    ChartSpec(fields=["tiers"], unit="tiers", labels=["tiers, 512-port build"]),
    ChartSpec(fields=["cfTiers"], unit="tiers", labels=["tiers, 256-port build"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())
