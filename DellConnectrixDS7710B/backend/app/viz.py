"""What the shared chart components draw for DellConnectrixDS7710B.

Declarations only: every value the frontend draws is read from the trace by
the field names given here."""

from __future__ import annotations

from twinkit.viz import ChartSpec, HeroCounterSpec, LedgerFlowSpec, TimelineSpec, Viz

LEDGERS: list[LedgerFlowSpec] = []

CHARTS = [
    ChartSpec(fields=["portsLicensed", "portsCabled"], unit="ports", labels=["ports licensed per switch", "ports cabled per switch"]),
    ChartSpec(fields=["pathsUp"], unit="paths", labels=["paths up, summed over hosts in service"]),
    ChartSpec(fields=["minPathsPerLun"], unit="paths", labels=["fewest paths any host has to its LUN"]),
    ChartSpec(fields=["hostsInService", "hostsWaiting"], unit="hosts", labels=["hosts carrying I/O", "hosts cabled, waiting for a licence"]),
    ChartSpec(fields=["logins"], unit="logins", labels=["fabric logins across both fabrics"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="hostsWithoutAPath",
        label="Hosts without a path",
        expected=0,
        unit="hosts",
        meaning="a host had lost its last path to its storage.",
        counterfactual_field="hostsWithoutAPathOneSwitch",
        counterfactual_label="with one switch, every host dual-cabled to it",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
