"""What the shared chart components draw for NvidiaKyber800VDC.

Declarations only. A band is a field of the trace step, or, for the loss of
one stage (which the step sums into ``lossWatts``), the engine's own ledger
function run at that step's busbar power. Every node's total is a field of
the step, so the drawn flow is held to ``grid == delivered + loss`` by
``tests/test_viz.py`` (see ``twinkit.viz``)."""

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

from .engine import BUS_VOLTS, CF_BUS_VOLTS, STAGES_54, STAGES_800, ledger, simulate

HERO_COUNTERS = [
    HeroCounterSpec(
        field="inRackAcDcConversions",
        label="AC-to-DC conversions in the rack",
        meaning="the rack still carries its own AC-to-DC power shelves",
        counterfactual_field="cfInRackAcDcConversions",
        counterfactual_label="54 V today",
    ),
]

GRID = "Grid"
SILICON = "Silicon"


def _stage_rows(stages, volts) -> tuple[list[LedgerRowSpec], list[float]]:
    """One loss band per stage and the delivered watts, per step."""
    per_step = [ledger(state.busbar_watts, stages, volts) for state in simulate()]
    losses = [
        LedgerRowSpec(
            source=GRID,
            sink=f"{stage.label} loss",
            values=[rows[i].loss_watts for rows in per_step],
        )
        for i, stage in enumerate(stages)
    ]
    return losses, [rows[-1].out_watts for rows in per_step]


_LOSSES_800, _ = _stage_rows(STAGES_800, BUS_VOLTS)
_LOSSES_54, _DELIVERED_54 = _stage_rows(STAGES_54, CF_BUS_VOLTS)

POWER_LEDGER = LedgerFlowSpec(
    id="power-path",
    title="Grid watts, delivered and lost, stage by stage",
    unit="W",
    label="800 V DC",
    rows=[LedgerRowSpec(source=GRID, sink=SILICON, field="deliveredWatts"), *_LOSSES_800],
    totals=[
        LedgerTotalSpec(node=GRID, side="source", field="gridWatts"),
        LedgerTotalSpec(node=SILICON, side="sink", field="deliveredWatts"),
    ],
    counterfactual_label="54 V today, same busbar power",
    counterfactual_rows=[LedgerRowSpec(source=GRID, sink=SILICON, values=_DELIVERED_54), *_LOSSES_54],
    counterfactual_totals=[LedgerTotalSpec(node=GRID, side="source", field="cfGridWatts")],
    note="Stage efficiencies are illustrative.",
)

CHARTS = [
    ChartSpec(
        fields=["deliveredWatts", "lossWatts"],
        kind="stack",
        total="gridWatts",
        unit="W",
        title="Drawn from the grid",
        labels=["delivered to silicon", "lost on the way"],
    ),
    ChartSpec(
        fields=["busbarAmps", "cfBusbarAmps"],
        unit="A",
        labels=["busbar current at 800 V", "busbar current at 54 V"],
    ),
    ChartSpec(fields=["busVolts"], unit="V", labels=["bus voltage"]),
    ChartSpec(
        fields=["conversionStages", "cfConversionStages"],
        labels=["conversions, grid to silicon", "conversions at 54 V"],
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[POWER_LEDGER],
    charts=CHARTS,
    # The playback note's own words for why the longest step is long.
    timeline=TimelineSpec(longest_reason="the insulation check and precharge of the 800 V bus"),
)

# The rectifier-trips scenario: the ledger's remainder (which exists to be
# zero), then where the watts come from and where they go, step by step.
FAILURE_VIZ = Viz(
    hero_counters=[
        HeroCounterSpec(
            field="ledgerGapWatts",
            label="watts the ledger cannot account for",
            meaning="grid plus storage no longer equalled delivered plus loss",
            unit="W",
        ),
        *HERO_COUNTERS,
    ],
    charts=[
        ChartSpec(
            fields=["gridWatts", "storageWatts"],
            kind="stack",
            total="supplyWatts",
            unit="W",
            title="Where the watts come from",
            labels=["from the grid", "from bus storage"],
        ),
        ChartSpec(
            fields=["deliveredWatts", "lossWatts"],
            kind="stack",
            total="supplyWatts",
            unit="W",
            title="Where they go",
            labels=["delivered to silicon", "lost on the way"],
        ),
        ChartSpec(
            fields=["deliveredShortfallWatts"],
            unit="W",
            labels=["delivered power below full load"],
        ),
        ChartSpec(
            fields=["busbarAmps", "cfBusbarAmps"],
            unit="A",
            labels=["busbar current at 800 V", "busbar current at 54 V"],
        ),
    ],
    timeline=TimelineSpec(longest_reason="the ride-through on bus storage"),
)
