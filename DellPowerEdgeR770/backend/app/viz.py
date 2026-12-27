"""What the shared chart components draw for DellPowerEdgeR770.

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

SUPPLIES = "Power supplies"

POWER_LEDGER = LedgerFlowSpec(
    id="power",
    title="Power by module: the management card wakes alone",
    unit="W",
    rows=[
        LedgerRowSpec(source=SUPPLIES, sink="DC-SCM (iDRAC10)", field="scmWatts"),
        LedgerRowSpec(source=SUPPLIES, sink="Host processor module", field="hostWatts"),
        LedgerRowSpec(source=SUPPLIES, sink="Fans, drives and cards", field="peripheralWatts"),
    ],
    totals=[LedgerTotalSpec(node=SUPPLIES, side="source", field="powerWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["scmWatts", "hostWatts", "peripheralWatts"],
        kind="stack",
        total="powerWatts",
        unit="W",
        title="DC power, by the module that draws it",
        labels=["DC-SCM", "host processor module", "fans, drives and cards"],
    ),
    ChartSpec(fields=["modulesIdentified"], unit="modules", labels=["modules identified"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="unverifiedHostWatts",
        label="Host watts drawn before the firmware was verified",
        expected=0,
        unit="W",
        meaning="Above zero would mean the processor board had power before its firmware was checked.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[POWER_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(),
)

#: The repair traces use the same fields; only the ledger's title differs.
REPAIR_VIZ = VIZ.model_copy(
    update={
        "ledgers": [
            POWER_LEDGER.model_copy(update={"title": "Power by module during the repair"})
        ]
    }
)
