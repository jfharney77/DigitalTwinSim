"""What the shared chart components draw for DellUltraSharp52.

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

WALL = "Wall socket"

POWER_LEDGER = LedgerFlowSpec(
    id="wall-power",
    title="The monitor's wall draw, by where it goes",
    unit="W",
    rows=[
        LedgerRowSpec(source=WALL, sink="Display", field="displayWatts"),
        LedgerRowSpec(source=WALL, sink="Laptop on Thunderbolt", field="hostWatts"),
        LedgerRowSpec(source=WALL, sink="Downstream ports", field="downstreamWatts"),
        LedgerRowSpec(source=WALL, sink="Conversion loss", field="lossWatts"),
    ],
    totals=[LedgerTotalSpec(node=WALL, side="source", field="wallWatts")],
    note="The 140 W contract is Dell's figure. The draw on each step is illustrative.",
)

CHARTS = [
    ChartSpec(
        fields=["displayWatts", "hostWatts", "downstreamWatts", "lossWatts"],
        kind="stack",
        total="wallWatts",
        unit="W",
        title="Wall draw on each step",
        labels=["display", "laptop on Thunderbolt", "downstream ports", "conversion loss"],
    ),
    ChartSpec(fields=["sourcesConnected", "sourcesShown"], labels=["computers connected", "computers on the panel"]),
    ChartSpec(fields=["cablesToMonitor"], labels=["cables into the monitor"]),
    ChartSpec(fields=["pixelsAssigned"], unit="px", labels=["pixels assigned to a computer"]),
    ChartSpec(
        fields=["extraMonitors", "cfMonitors"],
        labels=["extra monitors on this desk", "monitors the same desk needs without this one"],
    ),
    ChartSpec(
        fields=["docksOnDesk", "cfDocks"],
        labels=["docks on this desk", "docks the same desk needs without this one"],
    ),
    ChartSpec(
        fields=["keyboardsOnDesk", "cfKeyboards"],
        labels=["keyboards on this desk", "keyboards the same desk needs without this one"],
    ),
]

VIZ = Viz(ledgers=[POWER_LEDGER], charts=CHARTS, timeline=TimelineSpec())
