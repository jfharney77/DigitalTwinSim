"""What the shared chart components draw for DellPowerEdgeR960.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``).
The one exception is the access ledger's counterfactual, whose rows carry
values computed by the engine's own ``local_per_10k`` for the interleaved
policy on the same steps."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

from .engine import local_per_10k, plans

INSTALLED = "Installed memory"
ACCESSES = "Memory accesses"

MEMORY_LEDGER = LedgerFlowSpec(
    id="memory",
    title="Installed memory is in use, free, or not online with its processor",
    unit="GB",
    rows=[
        LedgerRowSpec(source=INSTALLED, sink="Database", field="memoryUsedGb"),
        LedgerRowSpec(source=INSTALLED, sink="Free", field="memoryFreeGb"),
        LedgerRowSpec(source=INSTALLED, sink="Not online", field="memoryNotOnlineGb"),
    ],
    totals=[LedgerTotalSpec(node=INSTALLED, side="source", field="memoryInstalledGb")],
)


def _interleaved_rows() -> tuple[list[float], list[float], list[float]]:
    """The same steps with memory interleaved: local, remote and total
    accesses per 10,000, from the engine's own function."""
    local, remote, total = [], [], []
    for plan in plans():
        if plan.querying:
            share = local_per_10k("interleaved", sum(plan.online))
            local.append(share)
            remote.append(10_000 - share)
            total.append(10_000)
        else:
            local.append(0)
            remote.append(0)
            total.append(0)
    return local, remote, total


_CF_LOCAL, _CF_REMOTE, _CF_TOTAL = _interleaved_rows()

ACCESS_LEDGER = LedgerFlowSpec(
    id="accesses",
    title="Of every 10,000 memory accesses, how many stay on the thread's own socket",
    unit="accesses",
    label="As placed on this step",
    rows=[
        LedgerRowSpec(source=ACCESSES, sink="Local socket", field="localPer10k"),
        LedgerRowSpec(source=ACCESSES, sink="Another socket", field="remotePer10k"),
    ],
    totals=[LedgerTotalSpec(node=ACCESSES, side="source", field="accessesPer10k")],
    counterfactual_label="The same accesses with memory interleaved",
    counterfactual_rows=[
        LedgerRowSpec(source=ACCESSES, sink="Local socket", values=_CF_LOCAL),
        LedgerRowSpec(source=ACCESSES, sink="Another socket", values=_CF_REMOTE),
    ],
    counterfactual_totals=[
        LedgerTotalSpec(node=ACCESSES, side="source", values=_CF_TOTAL),
    ],
    note="Zero on steps where no query runs.",
)

CHARTS = [
    ChartSpec(
        fields=["memoryUsedGb", "memoryFreeGb", "memoryNotOnlineGb"],
        kind="stack",
        total="memoryInstalledGb",
        unit="GB",
        title="The 16 TB installed, by where it stands",
        labels=["database", "free", "not online"],
    ),
    ChartSpec(
        fields=["latencyMultiple"],
        unit="x local",
        labels=["average access latency (illustrative ratio)"],
    ),
    ChartSpec(
        fields=["bandwidthPerSocketGbs"],
        unit="GB/s",
        labels=["memory traffic per socket (illustrative link capacity)"],
    ),
    ChartSpec(fields=["localPer10k"], unit="per 10,000", labels=["accesses that stay local"]),
    ChartSpec(fields=["socketsOnline"], unit="sockets", labels=["sockets online"]),
]

VIZ = Viz(
    ledgers=[MEMORY_LEDGER, ACCESS_LEDGER],
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason=(
            "training 64 DIMMs; the widths are playback dwell, and no "
            "duration is published"
        ),
    ),
)
