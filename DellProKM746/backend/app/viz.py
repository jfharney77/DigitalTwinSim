"""What the shared chart components draw for DellProKM746.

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

IN = "Put into the cell"

LEDGERS = [
    LedgerFlowSpec(
        id="cell-energy",
        title="Every joule put into the cell, by where it is now",
        unit="J",
        rows=[
            LedgerRowSpec(source=IN, sink="Keys and radio", field="deliveredJ"),
            LedgerRowSpec(source=IN, sink="Lost in the boost converter", field="converterLossJ"),
            LedgerRowSpec(source=IN, sink="Leaked inside the cell", field="leakedJ"),
            LedgerRowSpec(source=IN, sink="Still in the cell, usable", field="usableJ"),
            LedgerRowSpec(source=IN, sink="Still in the cell, below the cut-off", field="belowCutoffJ"),
        ],
        totals=[LedgerTotalSpec(node=IN, side="source", field="energyInJ")],
        note=(
            "Counted from the full charge the trace starts on, plus every charge since. "
            "All joules are the twin's estimates: Dell publishes no figure for the cell."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["cellV"],
        unit="V",
        labels=["cell voltage"],
    ),
    ChartSpec(
        fields=["usableJ", "belowCutoffJ"],
        kind="stack",
        total="storedJ",
        unit="J",
        title="Energy in the cell on each step",
        labels=["usable", "below the cut-off"],
    ),
    ChartSpec(
        fields=["daysLeft"],
        unit="days",
        labels=["days of typing left"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="unaccountedJ",
        label="joules unaccounted for",
        expected=0,
        unit="J",
        meaning="energy went into the cell that the ledger cannot place",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The five seconds from the cut-off are the step the twin exists to show.",
    ),
)
