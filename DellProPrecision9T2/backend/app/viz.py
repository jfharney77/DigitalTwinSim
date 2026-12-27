"""What the shared chart components draw for DellProPrecision9T2.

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

RATING = "Supply rating"

LEDGERS = [
    LedgerFlowSpec(
        id="budget",
        title="The supply's rating, spent and unspent by the running machine",
        unit="W",
        rows=[
            LedgerRowSpec(source=RATING, sink="Processor", field="cpuWatts"),
            LedgerRowSpec(source=RATING, sink="Card position 1", field="cardAWatts"),
            LedgerRowSpec(source=RATING, sink="Card position 2", field="cardBWatts"),
            LedgerRowSpec(source=RATING, sink="Everything else", field="restWatts"),
            LedgerRowSpec(source=RATING, sink="Headroom", field="headroomWatts"),
        ],
        totals=[LedgerTotalSpec(node=RATING, side="source", field="psuRatingWatts")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["cpuWatts", "cardAWatts", "cardBWatts", "restWatts"],
        kind="stack",
        total="dcWatts",
        unit="W",
        title="Running DC load, by what draws it",
        labels=["processor", "card position 1", "card position 2", "everything else"],
    ),
    ChartSpec(
        fields=["paperDcWatts", "psuRatingWatts"],
        unit="W",
        title="The build being weighed, at its listed watts, against the rating",
        labels=["sum on paper", "supply rating"],
    ),
    ChartSpec(fields=["loadPercent"], unit="%", labels=["share of the rating in use"]),
    ChartSpec(fields=["headroomWatts"], unit="W", labels=["headroom under the rating"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="overBudgetWatts",
        label="Watts the running machine draws above its supply's rating",
        expected=0,
        unit="W",
        meaning="a machine Dell built asked its supply for more than the rating; the one sum that passes the rating in this story is on paper",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
