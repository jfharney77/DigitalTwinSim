"""What the shared chart components draw for DellIDRAC.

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
    ChartSpec(fields=["powerWatts"], unit="W", labels=["standby power drawn by the iDRAC"]),
    ChartSpec(fields=["progressPercent"], unit="%", labels=["bring-up progress"]),
]

HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)

#: The predictive-failure trace draws its own sensor chart from the trace's
#: health readings, so it declares only the timeline. Bring-up progress and
#: BMC draw are flat there and would say nothing.
VIZ_PREDICTIVE = Viz(timeline=TimelineSpec())

#: The memory-ce-history trace draws its own DIMM panel from the trace's
#: memory readings; like predictive-failure it declares only the timeline.
VIZ_MEMORY = Viz(timeline=TimelineSpec())
