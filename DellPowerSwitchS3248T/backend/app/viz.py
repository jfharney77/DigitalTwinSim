"""What the shared chart components draw for DellPowerSwitchS3248T.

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
    ChartSpec(fields=["endpointsLinked", "endpointsReachable"], unit="endpoints",
              labels=["linked to the switch", "reachable from the management core"]),
    ChartSpec(fields=["portsFree"], unit="ports", labels=["copper ports free, of 48"]),
    ChartSpec(fields=["linkedGbps", "uplinkGbps"], unit="Gb/s",
              labels=["copper with a link, at most", "uplink"]),
    ChartSpec(fields=["supplyLoadPct"], unit="%",
              labels=["each supply's load at Dell's 212 W maximum"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="idracsCutOff",
        label="iDRACs cut off",
        expected=0,
        unit="iDRACs",
        meaning="a server could not be reached for repair when something else failed",
        counterfactual_field="inBandIdracsCutOff",
        counterfactual_label="managed over the data fabric",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
