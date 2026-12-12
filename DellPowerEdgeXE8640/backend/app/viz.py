"""What the shared chart components draw for DellPowerEdgeXE8640.

The ledger is the point: GPU heat goes by liquid to the radiator, the rest
goes straight to air, and both end in the room's air. The third band, building
water, is declared so the reader sees it stay empty."""

from __future__ import annotations

from twinkit.viz import (ChartSpec, HeroCounterSpec, LedgerFlowSpec,
                         LedgerRowSpec, LedgerTotalSpec, TimelineSpec, Viz)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="facilityWaterWatts",
        label="Heat carried out by facility water",
        unit="W",
        meaning="the server is connected to building water and is heating it",
    ),
]

SERVER = "Power into the server"

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Every watt in leaves as air; the liquid only moves it inside",
    unit="W",
    rows=[
        LedgerRowSpec(source=SERVER, sink="Liquid loops, then radiator, then air",
                      field="liquidLoopWatts"),
        LedgerRowSpec(source=SERVER, sink="Straight to air", field="directAirWatts"),
        LedgerRowSpec(source=SERVER, sink="Facility water", field="facilityWaterWatts"),
    ],
    totals=[LedgerTotalSpec(node=SERVER, side="source", field="itWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["liquidLoopWatts", "directAirWatts", "facilityWaterWatts"],
        kind="stack", total="itWatts", unit="W",
        title="Heat, by the way it leaves",
        labels=["via the liquid loops", "straight to air", "facility water"],
    ),
    ChartSpec(fields=["psuHeadroomWatts"], unit="W", labels=["supply headroom"]),
    ChartSpec(fields=["airflowCfm"], unit="CFM", labels=["air through the box (estimate)"]),
    ChartSpec(fields=["pumpsRunning"], labels=["loop pumps running (assumed count)"]),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, ledgers=[HEAT_LEDGER], charts=CHARTS,
          timeline=TimelineSpec(longest_reason="full load is where the room has to take it all"))
