"""What the shared chart components draw for DellPowerRack.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The trace counts connections and no step carries their total as a field, so
no flow ledger is declared: the hero counter and the charts carry the claim."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    TimelineSpec,
    Viz,
)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="inRackConnectionsMadeOnSite",
        label="In-rack connections made on site",
        unit="connections",
        meaning="a cable inside a rack was made on the data hall floor",
    ),
]

CHARTS = [
    ChartSpec(
        fields=["connectionsMadeAtFactory", "connectionsMadeOnSite"],
        unit="connections",
        title="Connections made, by where",
        labels=["at the factory", "on site"],
    ),
    ChartSpec(fields=["siteConnectionsRemaining"], unit="connections", labels=["site landings still to make"]),
    ChartSpec(fields=["racksValidated"], unit="racks", labels=["racks validated at the factory"]),
    ChartSpec(fields=["racksOnline"], unit="racks", labels=["racks online"]),
    ChartSpec(fields=["siteHours"], unit="h", labels=["hours on site"]),
    ChartSpec(fields=["elapsedHours"], unit="h", labels=["hours since the order"]),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, charts=CHARTS, timeline=TimelineSpec())
