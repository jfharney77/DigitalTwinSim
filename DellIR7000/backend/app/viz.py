"""What the shared chart components draw for DellIR7000.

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

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Heat in equals heat out",
    unit="W",
    rows=[
        LedgerRowSpec(source=IT, sink="Liquid loop", field="liquidWatts"),
        LedgerRowSpec(source=IT, sink="Room air", field="airWatts"),
    ],
    totals=[LedgerTotalSpec(node=IT, side="source", field="itLoadWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["liquidWatts", "airWatts"],
        kind="stack",
        total="itLoadWatts",
        unit="W",
        title="IT load, by where its heat goes",
        labels=["to the liquid loop", "to room air"],
    ),
    ChartSpec(fields=["flowLpm"], unit="L/min", labels=["coolant flow"]),
]

HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(
    ledgers=[HEAT_LEDGER],
    charts=CHARTS,
    # The playback note's own words for why the longest step is long.
    timeline=TimelineSpec(longest_reason="checking every pipe for leaks and flow"),
)
