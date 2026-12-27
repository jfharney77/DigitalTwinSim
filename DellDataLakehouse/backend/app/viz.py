"""What the shared chart components draw for DellDataLakehouse.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: rows in scope equal rows left plus rows moved only once
the scan has finished."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["rowsInScopeM", "rowsLeftAtSourceM", "rowsMovedToEngineM"],
        unit="M rows",
        labels=["rows in scope", "rows left at the source", "rows moved to the engine"],
    ),
    ChartSpec(fields=["movedToEngineGb"], unit="GB", labels=["data moved to the engine"]),
    ChartSpec(
        fields=["copiedToWarehouseGb", "warehouseCopyAvoidedGb"],
        unit="GB",
        labels=["copied into a warehouse first", "warehouse copy avoided"],
    ),
    ChartSpec(fields=["splitsPlanned", "splitsDone"], labels=["splits planned", "splits done"]),
    ChartSpec(fields=["workersScanning"], labels=["workers scanning"]),
    ChartSpec(fields=["rowsDiscardedAtEngineM"], unit="M rows", labels=["rows discarded at the engine"]),
    ChartSpec(fields=["resultRows"], unit="rows", labels=["rows in the answer"]),
    ChartSpec(fields=["elapsedMs"], unit="ms", labels=["time since submission"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
