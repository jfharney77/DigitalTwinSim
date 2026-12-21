"""What the shared chart components draw for DellPowerSwitchZ9432F.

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
    ChartSpec(fields=["opticsWatts", "opticsAskedWatts"], unit="W",
              labels=["optics powered, class watts", "optics plugged, class watts"]),
    ChartSpec(fields=["linksUp"], unit="links", labels=["400 GbE links up"]),
    ChartSpec(fields=["fansOk"], unit="fans", labels=["fan modules turning, of 7"]),
    ChartSpec(fields=["suppliesOk"], unit="supplies", labels=["power supplies delivering, of 2"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="opticsOverBudget",
        label="Optics refused",
        expected=0,
        unit="optics",
        meaning="a plugged optic asked for more watts than its port may hold on this airflow",
        counterfactual_field="reverseAirflowOverBudget",
        counterfactual_label="the same optics on reverse airflow",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
