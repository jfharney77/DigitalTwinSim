"""What the shared chart components draw for DellPowerSwitchS5232F.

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
    ChartSpec(fields=["leaves"], unit="leaves", labels=["leaves on the spines"]),
    ChartSpec(fields=["spinePortsUsed"], unit="ports", labels=["ports used on each spine, of 32"]),
    ChartSpec(fields=["leafDownGbps", "leafUplinkGbps"], unit="Gb/s",
              labels=["one leaf, server-facing", "one leaf, uplink on the spines that are up"]),
    ChartSpec(fields=["leafOversub"], unit=":1", labels=["one leaf's oversubscription"]),
    ChartSpec(fields=["pathsPerServer"], unit="links", labels=["uplinks a dual-homed server can leave on"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="serverPortsCutOff",
        label="Server ports cut off from other racks",
        expected=0,
        unit="ports",
        meaning="a rack had no spine left to reach the others through",
        counterfactual_field="oneSpineServerPortsCutOff",
        counterfactual_label="under a single spine",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
