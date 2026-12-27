"""What the shared chart components draw for DellPowerEdgeR6725.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). The trace carries one ledger
whose two sides are stated independently on every step: the watts each
consumer draws, and the watts each sink carries away. ``tests/test_viz.py``
holds ``liquid + air == system`` before it is drawn. On an order that
requires liquid the same watts are drawn a second time with no cold plates,
so the reader sees what the fans would have had to carry."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .models import Order

PROCESSORS, MEMORY, DRIVES, OTHER = "Processors", "Memory", "Drives", "Fans, board and cards"
LIQUID, AIR = "Liquid", "Air"

_REST_TO_AIR = [
    LedgerRowSpec(source=MEMORY, sink=AIR, field="memoryWatts"),
    LedgerRowSpec(source=DRIVES, sink=AIR, field="drivesWatts"),
    LedgerRowSpec(source=OTHER, sink=AIR, field="otherWatts"),
]

CHARTS = [
    ChartSpec(
        kind="stack",
        fields=["heatToLiquidWatts", "heatToAirWatts"],
        total="systemWatts",
        unit="W",
        title="Where the heat leaves",
        labels=["in liquid", "in air"],
    ),
    ChartSpec(
        fields=["faceVelocityMs", "faceVelocityTwoUMs", "allAirVelocityMs"],
        unit="m/s",
        title="Air speed needed (illustrative 20 K rise)",
        labels=[
            "through the 1U face",
            "through a face twice as tall",
            "through the 1U face if every watt left in air",
        ],
    ),
    ChartSpec(fields=["airflowM3H"], unit="m³/h", labels=["air the fans must move"]),
    ChartSpec(fields=["coldPlates"], labels=["DLC modules fitted"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "Reaching a steady temperature is the long stage: the heat sinks or cold "
        "plates, the chassis and the air or coolant take minutes to settle."
    ),
)


def viz_for(order: Order) -> Viz:
    """The declaration for one order. A refused order has a three-step trace
    of zeros, so it declares the timeline and nothing to draw on it."""
    if order.refused:
        return Viz(timeline=TimelineSpec())
    ledger = LedgerFlowSpec(
        id="heat-out",
        title="Every watt in, and the way it leaves",
        unit="W",
        label="This order" if order.dlc_required else "",
        rows=[
            LedgerRowSpec(source=PROCESSORS, sink=LIQUID, field="cpuToLiquidWatts"),
            LedgerRowSpec(source=PROCESSORS, sink=AIR, field="cpuToAirWatts"),
            *_REST_TO_AIR,
        ],
        totals=[
            LedgerTotalSpec(node=PROCESSORS, side="source", field="cpuWatts"),
            LedgerTotalSpec(node=LIQUID, side="sink", field="heatToLiquidWatts"),
            LedgerTotalSpec(node=AIR, side="sink", field="heatToAirWatts"),
        ],
        note=(
            "Processor watts are a share of Dell's TDP. Every other row is "
            "illustrative, and a cold plate is taken to carry all of its "
            "processor's heat (the twin's reading)."
        ),
    )
    if order.dlc_required:
        ledger.counterfactual_label = "The same watts with no cold plates"
        ledger.counterfactual_rows = [
            LedgerRowSpec(source=PROCESSORS, sink=AIR, field="cpuWatts"),
            *_REST_TO_AIR,
        ]
        ledger.counterfactual_totals = [
            LedgerTotalSpec(node=AIR, side="sink", field="systemWatts"),
        ]
    return Viz(ledgers=[ledger], charts=CHARTS, timeline=TIMELINE)
