"""What the shared chart components draw for DellPowerEdgeR7715.

Declarations only (``twinkit.viz``): the winner's yearly cost split into
hardware, licence and energy, the licence's share, and the winner's cores."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        kind="stack",
        fields=["hardwareYearUsd", "licenceYearUsd", "energyYearUsd"],
        total="costYearUsd",
        unit="$",
        title="The winning build's yearly cost: the server, the licences, the energy",
        labels=["hardware over four years", "licences", "energy (off unless set)"],
    ),
    ChartSpec(fields=["licenceSharePct"], unit="%", labels=["licence share of the yearly cost"]),
    ChartSpec(fields=["bestCores"], labels=["cores in the cheapest part"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "The step where the licence is nearly the whole yearly cost is the one the "
        "twin lingers on. The steps are licence prices, not times; the clock is only pacing."
    ),
)

VIZ = Viz(charts=CHARTS, timeline=TIMELINE)
