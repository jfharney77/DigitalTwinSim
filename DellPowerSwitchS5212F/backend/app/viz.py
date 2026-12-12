"""What the shared chart components draw for DellPowerSwitchS5212F.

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
    ChartSpec(fields=["downGbps", "upGbps"], unit="Gb/s", labels=["server-facing per switch", "uplink per switch"]),
    ChartSpec(fields=["oversubscription"], unit=":1", labels=["oversubscription, down over up"]),
    ChartSpec(fields=["serverGbpsEach"], unit="Gb/s", labels=["bandwidth each server has"]),
    ChartSpec(fields=["bufferUsedMb"], unit="MB", labels=["packet buffer in use on switch A (of 32)"]),
    ChartSpec(fields=["switchWatts"], unit="W", labels=["switch A draw (illustrative)"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="serversDown",
        label="Servers with no link",
        expected=0,
        unit="servers",
        meaning="a server had lost both of its cables while a switch was out.",
        counterfactual_field="singleSwitchServersDown",
        counterfactual_label="with one S5212F-ON",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
