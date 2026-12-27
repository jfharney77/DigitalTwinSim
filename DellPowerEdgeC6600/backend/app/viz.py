"""What the shared chart components draw for DellPowerEdgeC6600.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .engine import simulate
from .models import PowerOnState
from .scenarios import SCENARIO_ROWS

CHASSIS = "Chassis power"


def build_viz(trace: list[PowerOnState], scenario: bool = False) -> Viz:
    """The chassis ledger. A sled's draw is one entry of the step's
    ``sledWatts`` list, not a field of its own, so each band carries the
    engine's numbers for it, one per step."""
    sled_rows = [
        LedgerRowSpec(
            source=CHASSIS,
            sink=f"Sled {index + 1}",
            values=[float(state.sled_watts[index]) for state in trace],
        )
        for index in range(4)
    ]
    ledger = LedgerFlowSpec(
        id="chassis-power",
        title="Chassis power, by sled and by the plant they share",
        unit="W",
        rows=[*sled_rows, LedgerRowSpec(source=CHASSIS, sink="Shared fans and supplies", field="plantWatts")],
        totals=[LedgerTotalSpec(node=CHASSIS, side="source", field="powerWatts")],
        note="The watts are illustrative. Each sled's band moves on its own; only the shared plant follows the others.",
    )
    charts = [
        ChartSpec(fields=["powerWatts"], unit="W", labels=["chassis power"]),
        ChartSpec(fields=["plantWatts"], unit="W", labels=["shared fans and supplies"]),
        ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
        ChartSpec(fields=["sledsInOs"], labels=["sleds running an operating system"]),
        ChartSpec(fields=["bmcsUp"], labels=["sled management controllers up"]),
        ChartSpec(fields=["neighboursDisturbed"], labels=["neighbouring sleds disturbed"]),
    ]
    if not scenario:
        return Viz(ledgers=[ledger], charts=charts, timeline=TimelineSpec())
    # A scenario's clock is order only, so it draws no timeline of durations.
    charts.insert(0, ChartSpec(
        fields=["serversDownForOneRepair"], labels=["servers down for one repair"]
    ))
    return Viz(ledgers=[ledger], charts=charts)


VIZ = build_viz(simulate())
SCENARIO_VIZ = {
    scenario_id: build_viz(simulate(scenario_id), scenario=True)
    for scenario_id in SCENARIO_ROWS
}
