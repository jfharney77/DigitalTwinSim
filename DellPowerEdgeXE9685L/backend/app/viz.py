"""What the shared chart components draw for DellPowerEdgeXE9685L.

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

POWER = "Server power"

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Every watt in leaves as heat, in liquid or in air",
    unit="W",
    rows=[
        LedgerRowSpec(source=POWER, sink="Cold plates (liquid)", field="liquidWatts"),
        LedgerRowSpec(source=POWER, sink="Fans (air)", field="airWatts"),
    ],
    totals=[LedgerTotalSpec(node=POWER, side="source", field="powerWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["liquidWatts", "airWatts"],
        kind="stack",
        total="powerWatts",
        unit="W",
        title="Server power, by where its heat goes",
        labels=["to the cold plates", "to the fans"],
    ),
    ChartSpec(fields=["liquidSharePercent"], unit="%", labels=["share of heat in liquid"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
    ChartSpec(fields=["coolantRiseC"], unit="°C", labels=["coolant temperature rise"]),
    ChartSpec(fields=["coolantLpm"], unit="L/min", labels=["coolant flow"]),
]

HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(ledgers=[HEAT_LEDGER], charts=CHARTS, timeline=TimelineSpec())

#: The feed-lost scenario draws the same ledger and two charts of its own first.
FEED_VIZ = Viz(
    ledgers=[HEAT_LEDGER],
    charts=[
        ChartSpec(
            fields=["supplyOutputWatts", "supplyCapacityWatts"],
            unit="W",
            title="What the parts ask for, against what the supplies can give",
            labels=["asked of the supplies", "live supply capacity"],
        ),
        ChartSpec(fields=["gpuWattsEach"], unit="W", labels=["watts per GPU"]),
        *CHARTS[:3],
    ],
    timeline=TimelineSpec(),
)
