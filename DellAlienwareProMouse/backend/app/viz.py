"""What the shared chart components draw for DellAlienwareProMouse.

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

DRAIN = "Drain at this report rate"

LEDGERS = [
    LedgerFlowSpec(
        id="drain",
        title="The cell's drain at this report rate, in units of the drain at 1 kHz",
        unit="x",
        rows=[
            LedgerRowSpec(source=DRAIN, sink="Reports", field="reportDrain"),
            LedgerRowSpec(source=DRAIN, sink="Runs at any rate", field="fixedDrain"),
        ],
        totals=[LedgerTotalSpec(node=DRAIN, side="source", field="drainRelative")],
        note=(
            "The split is the straight line through Dell's two run times, 120 hours at 1 kHz "
            "and 32 hours at 4 kHz. Dell states the two figures and no model; the line is the twin's."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["clickAgeMs"],
        unit="ms",
        labels=["the press's age on the twin's clock (average case)"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="drainUnplaced",
        label="drain the line cannot place",
        expected=0,
        unit="x",
        meaning="the fixed part and the reports no longer add up to the drain at this rate",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The wait for the next report is the step the twin exists to show.",
    ),
)
