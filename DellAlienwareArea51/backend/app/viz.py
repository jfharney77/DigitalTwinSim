"""What the shared chart components draw for DellAlienwareArea51.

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

CASE = "Inside the case"

LEDGERS = [
    LedgerFlowSpec(
        id="air-in",
        title="Air in: all seven fans blow into the case",
        unit="CFM",
        rows=[
            LedgerRowSpec(source="Front fans", sink=CASE, field="frontCfm"),
            LedgerRowSpec(source="Bottom fans", sink=CASE, field="bottomCfm"),
            LedgerRowSpec(source="Top fans", sink=CASE, field="topCfm"),
        ],
        totals=[LedgerTotalSpec(node=CASE, side="sink", field="intakeCfm")],
    ),
    LedgerFlowSpec(
        id="air-out",
        title="Air out: the same air leaves through vents with no fan",
        unit="CFM",
        rows=[
            LedgerRowSpec(source=CASE, sink="Rear vent", field="rearVentCfm"),
            LedgerRowSpec(source=CASE, sink="Slot vent", field="slotVentCfm"),
        ],
        # Held to the intake total, not the exhaust total: the two vents
        # must carry exactly what the seven fans pushed in.
        totals=[LedgerTotalSpec(node=CASE, side="source", field="intakeCfm")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["cpuWatts", "gpuWatts", "restWatts"],
        kind="stack",
        total="heatWatts",
        unit="W",
        title="Heat to carry out, by what makes it",
        labels=["processor", "graphics card", "everything else"],
    ),
    ChartSpec(fields=["intakeCfm"], unit="CFM", labels=["air through the case"]),
    ChartSpec(fields=["pressurePa"], unit="Pa", labels=["pressure above the room"]),
    ChartSpec(fields=["exhaustRiseC"], unit="°C", labels=["exhaust air temperature rise"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="unfilteredIntakeCfm",
        label="Air entering without passing a filter",
        expected=0,
        unit="CFM",
        meaning="Above zero would mean the case was pulling room air in through its gaps, past the filters.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)

# The clogged-filter scenario draws the same things, plus the one number the
# total hides: what still comes up through the floor.
CLOG_VIZ = VIZ.model_copy(
    update={
        "charts": [
            ChartSpec(fields=["bottomCfm"], unit="CFM",
                      labels=["floor air under the graphics card"]),
            *CHARTS,
        ]
    }
)
