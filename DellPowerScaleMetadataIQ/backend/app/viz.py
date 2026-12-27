"""What the shared chart components draw for DellPowerScaleMetadataIQ.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: the index lags the clusters by design, so
documents plus pending changes do not equal entries on any step."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["entriesOnClustersK", "docsInIndexK"],
        unit="thousand",
        labels=["entries on the clusters", "documents in the index"],
    ),
    ChartSpec(fields=["changesNotInIndexK"], unit="thousand", labels=["changes not yet in the index"]),
    ChartSpec(fields=["changelistEntriesK"], unit="thousand", labels=["entries in the current changelists"]),
    ChartSpec(fields=["batchesSent"], labels=["batches sent to the index"]),
    ChartSpec(fields=["snapshotsHeld"], labels=["snapshots held"]),
    ChartSpec(fields=["docsMatchedK"], unit="thousand", labels=["documents the question matched"]),
    ChartSpec(fields=["queryMs"], unit="ms", labels=["query time"]),
    ChartSpec(fields=["directoriesWalkedByQuery"], labels=["directories walked by the query"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
