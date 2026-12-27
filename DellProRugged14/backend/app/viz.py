"""What the shared chart components draw for DellProRugged14.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds them to the
trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

SOURCE = "System load"

LEDGER = LedgerFlowSpec(
    id="load",
    title="What the bus delivers is what the three loads draw",
    unit="W",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="Compute", field="computeWatts"),
        LedgerRowSpec(source=SOURCE, sink="Display", field="displayWatts"),
        LedgerRowSpec(source=SOURCE, sink="Radios", field="radioWatts"),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="systemWatts")],
)

CHARTS = [
    ChartSpec(
        fields=["computeWatts", "displayWatts", "radioWatts"],
        kind="stack",
        total="systemWatts",
        unit="W",
        title="System power, by what draws it",
        labels=["compute", "display", "radios"],
    ),
    ChartSpec(fields=["leftBayWh"], unit="Wh", labels=["left bay charge"]),
    ChartSpec(fields=["rightBayWh"], unit="Wh", labels=["right bay charge"]),
    ChartSpec(fields=["deliveredWhTotal"], unit="Wh", labels=["energy delivered so far"]),
    ChartSpec(fields=["batteriesPresent"], unit="packs", labels=["battery packs present"]),
    ChartSpec(fields=["swapsCompleted"], unit="swaps", labels=["swaps completed"]),
    ChartSpec(fields=["powerInterruptions"], unit="", labels=["power interruptions"]),
    ChartSpec(fields=["unservedWh"], unit="Wh", labels=["energy the load asked for and did not get"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
