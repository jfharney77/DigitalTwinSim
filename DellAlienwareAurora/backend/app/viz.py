"""What the shared chart components draw for DellAlienwareAurora.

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

SUPPLY = "500 W supply"
WALL = "Wall outlet"

LEDGERS = [
    LedgerFlowSpec(
        id="budget",
        title="The supply's 500 W, by where it goes",
        unit="W",
        rows=[
            LedgerRowSpec(source=SUPPLY, sink="Processor rail", field="cpuRailWatts"),
            LedgerRowSpec(source=SUPPLY, sink="Graphics card", field="gpuWatts"),
            LedgerRowSpec(source=SUPPLY, sink="Everything else", field="restWatts"),
            LedgerRowSpec(source=SUPPLY, sink="Unspent", field="headroomWatts"),
        ],
        # Held to the rating, not to a sum of the bands: the four terms must
        # add up to exactly what Dell says the supply delivers.
        totals=[LedgerTotalSpec(node=SUPPLY, side="source", field="psuRatedWatts")],
    ),
    LedgerFlowSpec(
        id="wall",
        title="From the wall: what reaches the parts and what the supply keeps as heat",
        unit="W",
        rows=[
            LedgerRowSpec(source=WALL, sink="Delivered to the parts", field="dcLoadWatts"),
            LedgerRowSpec(source=WALL, sink="Heat in the supply", field="supplyHeatWatts"),
        ],
        totals=[LedgerTotalSpec(node=WALL, side="source", field="wallWatts")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["cpuRailWatts", "gpuWatts", "restWatts"],
        kind="stack",
        total="dcLoadWatts",
        unit="W",
        title="Load on the supply, by what draws it",
        labels=["processor rail", "graphics card", "everything else"],
    ),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["unspent of the 500 W"]),
    ChartSpec(fields=["wallWatts"], unit="W", labels=["drawn from the wall"]),
    ChartSpec(fields=["supplyHeatWatts"], unit="W", labels=["heat in the supply"]),
    ChartSpec(fields=["vrmLossWatts"], unit="W", labels=["lost in the processor's regulators"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="overBudgetWatts",
        label="Watts over the supply's rating",
        expected=0,
        unit="W",
        meaning="the build asked the supply for more than its 500 W",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
