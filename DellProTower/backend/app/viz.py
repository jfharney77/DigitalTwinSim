"""What the shared chart components draw for DellProTower. Declarations
only; ``tests/test_viz.py`` holds them to the trace."""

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

RATING = "180 W rating"

LEDGERS = [
    LedgerFlowSpec(
        id="budget",
        title="The supply's rating, spent and unspent",
        unit="W",
        rows=[
            LedgerRowSpec(source=RATING, sink="Processor", field="cpuWatts"),
            LedgerRowSpec(source=RATING, sink="Graphics card", field="cardWatts"),
            LedgerRowSpec(source=RATING, sink="Board, ports and fans", field="boardWatts"),
            LedgerRowSpec(source=RATING, sink="Memory", field="memoryWatts"),
            LedgerRowSpec(source=RATING, sink="Drive", field="driveWatts"),
            LedgerRowSpec(source=RATING, sink="Headroom", field="headroomWatts"),
        ],
        totals=[LedgerTotalSpec(node=RATING, side="source", field="psuRatingWatts")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["cpuWatts", "cardWatts", "boardWatts", "memoryWatts", "driveWatts"],
        kind="stack",
        total="dcWatts",
        unit="W",
        title="DC load, by what draws it",
        labels=["processor", "graphics card", "board, ports and fans", "memory", "drive"],
    ),
    ChartSpec(fields=["wallWatts"], unit="W", labels=["from the wall"]),
    ChartSpec(fields=["supplyHeatWatts"], unit="W", labels=["heat left in the supply"]),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["headroom under the 180 W rating"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="overBudgetWatts",
        label="Watts drawn past the supply's rating",
        expected=0,
        unit="W",
        meaning="an order the supply cannot carry was built and switched on",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, ledgers=LEDGERS, charts=CHARTS, timeline=TimelineSpec())


def viz_for(supply: str = "180") -> Viz:
    """The same drawings, naming the rating of the supply ordered."""
    if supply == "180":
        return VIZ
    return Viz.model_validate_json(VIZ.model_dump_json().replace("180 W", f"{supply} W"))
