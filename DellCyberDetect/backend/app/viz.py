"""What the shared chart components draw for DellCyberDetect.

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

LEDGERS: list[LedgerFlowSpec] = []

CHARTS = [
    ChartSpec(fields=["snapshotsTaken", "snapshotsCorrupted"], unit="snapshots", labels=["snapshots taken", "snapshots holding encrypted data"]),
    ChartSpec(fields=["metadataAlerts"], unit="alerts", labels=["alerts raised from metadata alone"]),
    ChartSpec(fields=["contentConfidencePercent"], unit="%", labels=["confidence from reading the content"]),
    ChartSpec(fields=["recoveryPointAgeHours"], unit="h", labels=["age of the copy recovered from"]),
]

HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)

#: The intermittent-encryption scenario (DCI-223) also draws how little one
#: attacked file's entropy moves. Kept apart so no other answer changes.
VIZ_INTERMITTENT = VIZ.model_copy(
    update={
        "charts": [
            *CHARTS,
            ChartSpec(fields=["ruinedFiles"], unit="files", labels=["files ruined in the newest copy"]),
            ChartSpec(fields=["fileEntropyBits"], unit="bits/byte", labels=["entropy of an attacked file"]),
        ]
    }
)
