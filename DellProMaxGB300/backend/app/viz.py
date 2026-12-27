"""What the shared chart components draw for DellProMaxGB300.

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

SOURCE = "Weights read from storage"

LEDGER = LedgerFlowSpec(
    id="weights",
    title="Every gigabyte of weights read from storage is mapped once, in one memory or the other",
    unit="GB",
    rows=[
        LedgerRowSpec(source=SOURCE, sink="GPU memory (HBM)", field="weightsHbmGb"),
        LedgerRowSpec(source=SOURCE, sink="CPU memory (LPDDR)", field="weightsLpddrGb"),
    ],
    totals=[LedgerTotalSpec(node=SOURCE, side="source", field="storageReadGb")],
)

CHARTS = [
    ChartSpec(
        fields=["weightsHbmGb", "weightsLpddrGb"],
        kind="stack",
        total="storageReadGb",
        unit="GB",
        title="Model weights, by the memory that holds them",
        labels=["in GPU memory", "in CPU memory"],
    ),
    ChartSpec(fields=["powerWatts"], unit="W", labels=["power from the supply"]),
    ChartSpec(fields=["c2cGbps"], unit="GB/s", labels=["traffic on the CPU-to-GPU link"]),
    ChartSpec(fields=["tokensPerSecond"], unit="tokens/s", labels=["tokens generated"]),
    ChartSpec(fields=["coherentMemoryGb"], unit="GB", labels=["memory in the one address space"]),
    ChartSpec(fields=["explicitCopiesGb"], unit="GB", labels=["weights copied between memories"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
