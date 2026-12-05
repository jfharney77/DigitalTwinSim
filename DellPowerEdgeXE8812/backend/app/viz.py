"""What the shared chart components draw for DellPowerEdgeXE8812.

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

IT = "IT load"

LEDGERS = [
    LedgerFlowSpec(
        id="heat",
        title="Every watt in leaves in liquid",
        unit="W",
        rows=[
            LedgerRowSpec(source=IT, sink="Liquid loop", field="liquidWatts"),
            LedgerRowSpec(source=IT, sink="Room air", field="airWatts"),
        ],
        totals=[LedgerTotalSpec(node=IT, side="source", field="itWatts")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["liquidWatts", "airWatts"],
        kind="stack",
        total="itWatts",
        unit="W",
        title="IT load, by where its heat goes",
        labels=["to the liquid loop", "to room air"],
    ),
    ChartSpec(fields=["flowLpm"], unit="L/min", labels=["coolant flow"]),
    ChartSpec(fields=["coolantRiseC"], unit="°C", labels=["coolant temperature rise"]),
    ChartSpec(fields=["domainsFused"], unit="domains", labels=["NVLink domains fused"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="airWatts",
        label="Heat leaving in air",
        expected=0,
        unit="W",
        meaning="Above zero would mean some heat left through the room air, and this rack has no fans to move it.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
