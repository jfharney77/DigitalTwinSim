"""What the shared chart components draw for DellPowerSwitchSN6600.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The ledger is the fanless rack: every electrical watt the switches draw
leaves in the coolant. The air band is declared so the reader sees it stay
empty, and the two hero counters are the ones that exist to be zero."""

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

HERO_COUNTERS = [
    HeroCounterSpec(
        field="fansInRack",
        label="Fans in the rack",
        unit="fans",
        meaning="a switch in the rack carries a fan",
    ),
    HeroCounterSpec(
        field="airWatts",
        label="Heat left in air",
        unit="W",
        meaning="some of the switches' heat is leaving in room air",
    ),
]

POWER = "Switch power"

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Every watt the switches draw leaves in the coolant",
    unit="W",
    rows=[
        LedgerRowSpec(source=POWER, sink="Coolant loop (liquid)", field="liquidWatts"),
        LedgerRowSpec(source=POWER, sink="Room air", field="airWatts"),
    ],
    totals=[LedgerTotalSpec(node=POWER, side="source", field="itWatts")],
)

CHARTS = [
    ChartSpec(fields=["itWatts"], unit="W", labels=["switch power"]),
    ChartSpec(fields=["flowLpm"], unit="L/min", labels=["coolant flow"]),
    ChartSpec(fields=["coolantRiseC"], unit="°C", labels=["coolant temperature rise"]),
    ChartSpec(fields=["switchesFlooded"], unit="switches", labels=["switches flooded"]),
    ChartSpec(fields=["linksUp"], unit="links", labels=["links up"]),
    ChartSpec(fields=["switchingTbps"], unit="Tb/s", labels=["switching capacity online"]),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[HEAT_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(),
)
