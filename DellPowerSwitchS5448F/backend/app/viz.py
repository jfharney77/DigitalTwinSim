"""What the shared chart components draw for DellPowerSwitchS5448F.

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
    ChartSpec(fields=["capacityPercent"], unit="%", labels=["share of the pair's capacity forwarding"]),
    ChartSpec(fields=["serverFacingGbps", "uplinkGbps"], unit="Gb/s", labels=["server-facing capacity", "uplink capacity"]),
    ChartSpec(fields=["bondMembersUp"], unit="links", labels=["member links up in each server's bond"]),
    ChartSpec(fields=["bondsUp"], unit="servers", labels=["servers whose bond is up"]),
    ChartSpec(fields=["versionsInDomain"], unit="versions", labels=["network OS versions in the pair"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="bondsDown",
        label="Server bonds down",
        expected=0,
        unit="servers",
        meaning="Above zero would mean a server lost both of its links while a leaf was reloading.",
        counterfactual_field="singleSwitchServersDown",
        counterfactual_label="with one top-of-rack switch",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)

#: The failure traces (TI-060): bonds down stays 0 in both, so the counter
#: that tells them apart is how many leaves claim to be primary.
SCENARIO_VIZ = Viz(
    hero_counters=[
        HeroCounterSpec(
            field="bondsDown",
            label="Server bonds down",
            expected=0,
            unit="servers",
            meaning="a server lost both of its links",
        ),
        HeroCounterSpec(
            field="leavesClaimingPrimary",
            label="Leaves claiming primary",
            expected=1,
            meaning="each leaf believes the other is dead, while every bond still reads healthy",
        ),
    ],
    ledgers=[],
    charts=[
        ChartSpec(fields=["capacityPercent"], unit="%", labels=["share of the pair's capacity forwarding"]),
        ChartSpec(fields=["leavesClaimingPrimary"], unit="", labels=["leaves claiming primary"]),
        ChartSpec(fields=["bondMembersUp"], unit="links", labels=["member links up in each server's bond"]),
    ],
    timeline=TimelineSpec(),
)
