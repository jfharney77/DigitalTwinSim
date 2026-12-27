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
WARMING = "Coolant warming"
COOLING = "Coolant giving heat back"

# The loop's ledger with the coolant inventory in it: IT heat either crosses
# to facility water or warms the coolant, and facility water takes what
# crosses plus whatever stored heat the coolant gives back. Settled, the two
# inventory bands are zero and heat in equals heat removed.
HEAT_LEDGER = LedgerFlowSpec(
    id="heat",
    title="Heat in, heat removed, heat stored",
    unit="kW",
    rows=[
        LedgerRowSpec(source=IT, sink=FACILITY, field="itToFacilityKw"),
        LedgerRowSpec(source=IT, sink=WARMING, field="storageInKw"),
        LedgerRowSpec(source=COOLING, sink=FACILITY, field="storageOutKw"),
    ],
    totals=[
        LedgerTotalSpec(node=IT, side="source", field="itLoadKw"),
        LedgerTotalSpec(node=FACILITY, side="sink", field="heatRemovedKw"),
    ],
)

CAP_LABEL = "IRC cap"
CAP_OFF_LABEL = "IRC cap: off (policy uncoordinated)"

CHARTS = [
    ChartSpec(fields=["heatRemovedKw"], unit="kW", labels=["heat moved"]),
    ChartSpec(fields=["facValvePct"], unit="%", labels=["facility valve"]),
    ChartSpec(fields=["secSupplyC"], unit="°C", labels=["coolant supply"]),
    ChartSpec(fields=["chipTempC"], unit="°C", labels=["hottest silicon"]),
    ChartSpec(fields=["capPct"], unit="%", labels=[CAP_LABEL]),
    ChartSpec(fields=["groupsOnline"], labels=["banks online"]),
    ChartSpec(fields=["dewMarginC"], unit="K", labels=["dew margin"]),
]

VIZ = Viz(ledgers=[HEAT_LEDGER], charts=CHARTS)


def viz_for(policy: str) -> Viz:
    """The declarations for one run. With the IRC's policy off there is no
    cap, and a chart reading a flat 100% would say the controller is fine,
    so its label says it is off (the instruments read 'off' the same way)."""
    if policy != "uncoordinated":
        return VIZ
    charts = [
        c.model_copy(update={"labels": [CAP_OFF_LABEL]}) if c.fields == ["capPct"] else c
        for c in CHARTS
    ]
    return Viz(ledgers=[HEAT_LEDGER], charts=charts)
