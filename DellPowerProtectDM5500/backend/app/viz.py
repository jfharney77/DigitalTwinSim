"""What the shared chart components draw for DellPowerProtectDM5500.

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
    ChartSpec(fields=["rawTb", "allowedTb", "licensedTb", "storedTb"], unit="TB",
              labels=["drives fitted", "allowed by Dell", "licensed", "stored (example)"]),
    ChartSpec(fields=["cacheGbPerTb"], unit="GB",
              labels=["cache for each terabyte allowed"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="licensedAboveFittedTb",
        label="licensed beyond the hardware",
        expected=0,
        unit="TB",
        meaning="a licence covers terabytes Dell does not allow on these drives",
    ),
    HeroCounterSpec(
        field="capacityAboveCacheTb",
        label="in use beyond the cache",
        expected=0,
        unit="TB",
        meaning="the appliance passed 24 TB with slot 3 still empty",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
