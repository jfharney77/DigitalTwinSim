"""What the shared chart components draw for DellPowerEdgeXR9700.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The ledger is the sealed box: heat made inside either leaves through the
shell or, before the pump runs, soaks into cold metal. The third band, heat
carried out by outside air, is declared so the reader sees it stay empty."""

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
        field="outsideAirThroughEnclosureCfm",
        label="Outside air through the enclosure",
        unit="CFM",
        meaning="the enclosure has an opening and outside air is passing through it",
    ),
]

INSIDE = "Heat made inside"

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Heat made inside leaves through the shell, never in outside air",
    unit="W",
    rows=[
        LedgerRowSpec(source=INSIDE, sink="Shell heat exchanger", field="shellWatts"),
        LedgerRowSpec(source=INSIDE, sink="Warming cold metal", field="warmingWatts"),
        LedgerRowSpec(source=INSIDE, sink="Outside air through the box", field="ventedWatts"),
    ],
    totals=[LedgerTotalSpec(node=INSIDE, side="source", field="insideWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["shellWatts", "warmingWatts", "ventedWatts"],
        kind="stack",
        total="insideWatts",
        unit="W",
        title="Heat made inside, by where it goes",
        labels=["out through the shell", "warming cold metal", "outside air through the box"],
    ),
    ChartSpec(
        fields=["ambientC", "coolantC", "siliconC"],
        unit="°C",
        title="Temperatures",
        labels=["outside air", "coolant", "silicon"],
    ),
    ChartSpec(fields=["headroomC"], unit="°C", labels=["silicon headroom"]),
    ChartSpec(fields=["pumpPercent"], unit="%", labels=["pump speed"]),
    ChartSpec(fields=["heaterWatts"], unit="W", labels=["heater module"]),
    ChartSpec(fields=["sectorsOnAir"], unit="sectors", labels=["sectors on air"]),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[HEAT_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(),
)
