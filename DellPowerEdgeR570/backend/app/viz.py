"""What the shared chart components draw for DellPowerEdgeR570.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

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

from .models import Scenario

CORES = "Cores bought"
MEMORY = "Memory ceiling bought"

CORE_LEDGER = LedgerFlowSpec(
    id="cores",
    title="Cores: bought, used, and stranded",
    unit="cores",
    rows=[
        LedgerRowSpec(source=CORES, sink="In use by a workload", field="usedCores"),
        LedgerRowSpec(source=CORES, sink="Stranded: nothing waiting can use them", field="strandedCores"),
        LedgerRowSpec(source=CORES, sink="Still open to the fleet", field="openCores"),
    ],
    totals=[LedgerTotalSpec(node=CORES, side="source", field="boughtCores")],
)

MEMORY_LEDGER = LedgerFlowSpec(
    id="memory",
    title="Memory: bought, used, and stranded",
    unit="GB",
    rows=[
        LedgerRowSpec(source=MEMORY, sink="In use by a workload", field="usedMemoryGb"),
        LedgerRowSpec(source=MEMORY, sink="Stranded: nothing waiting can use it", field="strandedMemoryGb"),
        LedgerRowSpec(source=MEMORY, sink="Still open to the fleet", field="openMemoryGb"),
    ],
    totals=[LedgerTotalSpec(node=MEMORY, side="source", field="boughtMemoryGb")],
)

CHARTS = [
    ChartSpec(
        fields=[
            "openedFirst", "openedByCores", "openedByMemory",
            "openedByAccelerators", "openedByPower",
        ],
        kind="stack",
        total="serverCount",
        unit="servers",
        title="Servers, by what opened them",
        labels=["the first server", "cores", "memory", "accelerator positions", "power budget"],
    ),
    ChartSpec(fields=["strandedCores"], unit="cores", labels=["cores stranded"]),
    ChartSpec(fields=["strandedMemoryGb"], unit="GB", labels=["memory stranded"]),
    ChartSpec(fields=["workloadsOffline"], unit="workloads", labels=["workloads offline"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="serversOverLimit",
        label="Servers holding more than their limits allow",
        expected=0,
        unit="servers",
        meaning=(
            "Above zero would mean a workload was placed on a server without "
            "the cores, memory, accelerator position or watts for it."
        ),
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[CORE_LEDGER, MEMORY_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(),
)


def viz_for(scenario: Scenario) -> Viz:
    """``VIZ``, with the spare as its own band of the server stack in an N+1
    scenario, so the bands still sum to the server count."""
    if scenario.spare_policy != "n+1":
        return VIZ
    stack = CHARTS[0]
    stack = stack.model_copy(update={
        "fields": [*stack.fields, "openedAsSpare"],
        "labels": [*stack.labels, "the spare"],
    })
    return VIZ.model_copy(update={"charts": [stack, *CHARTS[1:]]})
