"""What the shared chart components draw for DellPro14Premium.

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

LEDGERS: list[LedgerFlowSpec] = []

CHARTS = [
    ChartSpec(fields=["durationMinutes"], unit="min", labels=["time spent in each step"]),
    ChartSpec(fields=["userActions"], unit="actions", labels=["things the user had to do"]),
    ChartSpec(fields=["osHopsOnPath"], unit="hops", labels=["operating systems on IT's path to the laptop"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="devicesShipped",
        label="Laptops shipped for repair",
        expected=0,
        unit="laptops",
        meaning="Above zero would mean the laptop had to leave the user's desk to be fixed.",
        counterfactual_field="shippedWithoutOob",
        counterfactual_label="with no out-of-band management",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
