"""What the shared chart components draw for the CDU simulator.

Declarations only: field names of a trace tick. The strip charts that used
to be written out one by one in the frontend's ``StripCharts.tsx`` are the
``CHARTS`` list here, drawn by ``@twinsim/twin-ui``'s ``TraceCharts``; the
ledger is the loop's identity, heat in equals heat removed, with each side's
total read from its own field (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, LedgerFlowSpec, LedgerRowSpec, LedgerTotalSpec, Viz

IT = "IT heat"
FACILITY = "Facility water"

HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Heat in equals heat removed",
    unit="kW",
    rows=[LedgerRowSpec(source=IT, sink=FACILITY, field="heatRemovedKw")],
    totals=[
        LedgerTotalSpec(node=IT, side="source", field="itLoadKw"),
        LedgerTotalSpec(node=FACILITY, side="sink", field="heatRemovedKw"),
    ],
)

CHARTS = [
    ChartSpec(fields=["heatRemovedKw"], unit="kW", labels=["heat moved"]),
    ChartSpec(fields=["secSupplyC"], unit="°C", labels=["coolant supply"]),
    ChartSpec(fields=["chipTempC"], unit="°C", labels=["hottest silicon"]),
    ChartSpec(fields=["capPct"], unit="%", labels=["IRC cap"]),
    ChartSpec(fields=["groupsOnline"], labels=["banks online"]),
    ChartSpec(fields=["dewMarginC"], unit="K", labels=["dew margin"]),
]

VIZ = Viz(ledgers=[HEAT_LEDGER], charts=CHARTS)
