"""What the shared chart components draw for DellProMaxGB10.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The weights do not form a ledger on every step (the refused load requests
141 GB and places none), so no flow is declared: the hero counter and the
charts carry the claim."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    TimelineSpec,
    Viz,
)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="switchesBetweenUnits",
        label="Switches between the units",
        unit="switches",
        meaning="the two units are joined through a network switch, not one cable",
    ),
]

CHARTS = [
    ChartSpec(
        fields=["memoryPoolGb", "requestedModelGb"],
        unit="GB",
        title="Memory pool against the model asked for",
        labels=["memory pool", "model requested"],
    ),
    ChartSpec(
        fields=["weightsFirstGb", "weightsSecondGb"],
        unit="GB",
        title="Weights resident, by unit",
        labels=["first unit", "second unit"],
    ),
    ChartSpec(fields=["addressSpaces"], unit="spaces", labels=["address spaces"]),
    ChartSpec(fields=["cableTransferredGb"], unit="GB", labels=["weights sent over the cable"]),
    ChartSpec(fields=["tokensPerSecond"], unit="tokens/s", labels=["token rate"]),
    ChartSpec(fields=["powerWatts"], unit="W", labels=["power, both units"]),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, charts=CHARTS, timeline=TimelineSpec())
