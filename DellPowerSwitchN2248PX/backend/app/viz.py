"""What the shared chart components draw for DellPowerSwitchN2248PX.

Declarations only: every value the frontend draws is read from the trace by
the field names given here."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    LedgerFlowSpec,
    TimelineSpec,
    Viz,
)

LEDGERS: list[LedgerFlowSpec] = []

CHARTS = [
    ChartSpec(fields=["poeBudgetW", "poeReservedW", "poeDrawnW"], unit="W",
              labels=["PoE budget for the feed", "reserved for powered ports", "drawn by devices (estimate)"]),
    ChartSpec(fields=["poeDemandW"], unit="W", labels=["what every plugged-in device would reserve"]),
    ChartSpec(fields=["portsPowered", "portsDenied"], unit="ports", labels=["ports powered", "ports denied"]),
    ChartSpec(fields=["lineVoltage"], unit="V", labels=["closet circuit, nominal"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="reservedOverBudgetW",
        label="Watts reserved above the budget",
        expected=0,
        unit="W",
        meaning="the switch promised devices more power than its supplies can spare",
        counterfactual_field="shortfallW",
        counterfactual_label="asked for beyond the budget",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
