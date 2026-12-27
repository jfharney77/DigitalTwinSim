"""What the shared chart components draw for DellPowerEdgeR760xd2.

Declarations only (``twinkit.viz``). The ledger is the heat the air picks
up, zone by zone in the order the air meets them; its total is the system
draw, and ``tests/test_engine.py`` holds exhaust = inlet + draw / m_cp."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .models import BuildSummary

AIR = "Air out of the back"

CHARTS = [
    ChartSpec(
        kind="stack",
        fields=["frontDrivesWatts", "middleDrivesWatts", "cpuWatts", "otherWatts", "rearDrivesWatts"],
        total="systemWatts",
        unit="W",
        title="Heat picked up so far, in the order the air meets it",
        labels=["front row", "middle row", "processors", "memory, board, cards", "rear module"],
    ),
    ChartSpec(fields=["fanDutyPct"], unit="%", labels=["fan duty (settled)"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "Settling is the long stage: the fans step up and down until the hottest "
        "part sits just under its limit (wall-clock times are illustrative)."
    ),
)


def viz_for(build: BuildSummary) -> Viz:
    """A refused build has a two-step trace with nothing to draw."""
    if build.refused:
        return Viz(timeline=TimelineSpec())
    ledger = LedgerFlowSpec(
        id="heat-into-air",
        title="Every watt in, and the air that carries it out",
        unit="W",
        rows=[
            LedgerRowSpec(source="Front row", sink=AIR, field="frontDrivesWatts"),
            LedgerRowSpec(source="Middle row", sink=AIR, field="middleDrivesWatts"),
            LedgerRowSpec(source="Processors", sink=AIR, field="cpuWatts"),
            LedgerRowSpec(source="Memory, board, cards", sink=AIR, field="otherWatts"),
            LedgerRowSpec(source="Rear module", sink=AIR, field="rearDrivesWatts"),
        ],
        totals=[LedgerTotalSpec(node=AIR, side="sink", field="systemWatts")],
        note=(
            "Disk watts are the drive maker's maximum workload; processor watts are "
            "the TDP; memory, board, cards and the rear SSDs are estimates."
        ),
    )
    return Viz(ledgers=[ledger], charts=CHARTS, timeline=TIMELINE)
