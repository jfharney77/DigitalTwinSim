"""What the shared chart components draw for DellProMaxSlim. Declarations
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

RATING = "360 W rating"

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
    ChartSpec(fields=["primaryRailAmps"], unit="A", labels=["processor current on 12VA (rail limit 18 A)"]),
    ChartSpec(fields=["slotHeadroomWatts"], unit="W", labels=["room left in the slot's 75 W"]),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["headroom under 360 W"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="unsupportedConfigurations",
        label="Offered builds the slot cannot power",
        expected=0,
        unit="",
        meaning="Dell offers a card that asks for more than the 75 W its slot can give",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, ledgers=LEDGERS, charts=CHARTS, timeline=TimelineSpec())


def viz_for(supply: str = "360") -> Viz:
    """The same drawings, naming the rating of the unit selected."""
    if supply == "360":
        return VIZ
    return Viz.model_validate_json(VIZ.model_dump_json().replace("360 W", f"{supply} W"))
