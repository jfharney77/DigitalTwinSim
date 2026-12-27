"""What the shared chart components draw for DellProMaxTowerT2.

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

WALL = "Wall socket"
RATING = "Supply rating"

LEDGERS = [
    LedgerFlowSpec(
        id="budget",
        title="The supply's rating, spent and unspent",
        unit="W",
        rows=[
            LedgerRowSpec(source=RATING, sink="Processor", field="cpuWatts"),
            LedgerRowSpec(source=RATING, sink="Graphics card", field="gpuWatts"),
            LedgerRowSpec(source=RATING, sink="Everything else", field="restWatts"),
            LedgerRowSpec(source=RATING, sink="Headroom", field="headroomWatts"),
        ],
        totals=[LedgerTotalSpec(node=RATING, side="source", field="psuRatingWatts")],
    ),
    LedgerFlowSpec(
        id="wall",
        title="What the wall supplies, and what the supply loses as heat",
        unit="W",
        rows=[
            LedgerRowSpec(source=WALL, sink="DC to the machine", field="dcWatts"),
            LedgerRowSpec(source=WALL, sink="Lost in the supply", field="lossWatts"),
        ],
        totals=[LedgerTotalSpec(node=WALL, side="source", field="wallWatts")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["cpuWatts", "gpuWatts", "restWatts"],
        kind="stack",
        total="dcWatts",
        unit="W",
        title="DC load, by what draws it",
        labels=["processor", "graphics card", "everything else"],
    ),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["headroom under the rating"]),
    ChartSpec(fields=["loadPercent"], unit="%", labels=["share of the rating in use"]),
    ChartSpec(fields=["efficiencyPercent"], unit="%", labels=["supply efficiency"]),
    ChartSpec(fields=["psuRatingWatts"], unit="W", labels=["supply rating"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="overBudgetWatts",
        label="Watts drawn above the supply's rating",
        expected=0,
        unit="W",
        meaning="Above zero would mean the parts asked for more than the supply chosen at purchase can give.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
