"""What the shared chart components draw for DellPowerEdgeXE9785L.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

LEDGERS: list[LedgerFlowSpec] = []

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
    ChartSpec(fields=["linksTrained"], unit="links", labels=["GPU-to-GPU links trained"]),
    ChartSpec(fields=["gpuFabricGbps"], unit="GB/s", labels=["bandwidth out of each GPU to its seven peers"]),
    ChartSpec(fields=["hbmGbOnline"], unit="GB", labels=["GPU memory online"]),
    ChartSpec(fields=["nicsUp"], unit="NICs", labels=["network cards up"]),
    ChartSpec(fields=["coolantLpm"], unit="L/min", labels=["coolant flow"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="switchHops",
        label="Switch hops between any two GPUs",
        expected=0,
        unit="hops",
        meaning="Above zero would mean two GPUs could only reach each other through a switch.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
