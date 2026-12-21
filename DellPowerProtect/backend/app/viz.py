"""What the shared chart components draw for DellPowerProtect.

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

STORED = "Stored on the appliance"

LEDGERS: list[LedgerFlowSpec] = []

CHARTS = [
    ChartSpec(fields=["logicalTb", "storedTb"], unit="TB", labels=["data protected", "space it takes after deduplication"]),
    ChartSpec(fields=["copiesScanned", "copiesFlagged"], unit="copies", labels=["vault copies scanned", "vault copies flagged"]),
]

HERO_COUNTERS: list[HeroCounterSpec] = []

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)


# The cleaning scenario's states extend the happy path's with a capacity
# ledger (app/models.py, CleaningState): stored space is live data, space
# the next clean can return, and space something still holds.
CLEANING_VIZ = Viz(
    ledgers=[
        LedgerFlowSpec(
            id="capacity",
            title="What the stored space is, and what holds it",
            unit="TB",
            rows=[
                LedgerRowSpec(source=STORED, sink="Live backups", field="liveTb"),
                LedgerRowSpec(source=STORED, sink="Reclaimable by cleaning", field="reclaimableTb"),
                LedgerRowSpec(source=STORED, sink="Pinned by replication", field="heldByReplicationTb"),
                LedgerRowSpec(source=STORED, sink="Pinned by a snapshot", field="heldBySnapshotTb"),
                LedgerRowSpec(source=STORED, sink="Pinned by Retention Lock", field="heldByLockTb"),
            ],
            totals=[LedgerTotalSpec(node=STORED, side="source", field="storedTb")],
        ),
    ],
    charts=[
        ChartSpec(
            fields=["liveTb", "reclaimableTb", "heldByReplicationTb", "heldBySnapshotTb", "heldByLockTb"],
            kind="stack",
            total="storedTb",
            unit="TB",
            title="Stored space, by what it is",
            labels=["live backups", "reclaimable by cleaning", "pinned by replication", "pinned by a snapshot", "pinned by Retention Lock"],
        ),
        ChartSpec(fields=["capacityTb"], unit="TB", labels=["usable capacity"]),
        ChartSpec(fields=["cleanableTb", "reclaimedTb"], unit="TB", labels=["reported as cleanable", "returned by cleaning so far"]),
        ChartSpec(fields=["lockDaysLeft"], unit="days", labels=["days until the Retention Lock ends"]),
    ],
    timeline=TimelineSpec(),
)


# The encrypted-backups scenario: what the stored space is made of.
ENCRYPTED_VIZ = Viz(
    ledgers=[
        LedgerFlowSpec(
            id="stored",
            title="What the stored space is",
            unit="TB",
            rows=[
                LedgerRowSpec(source=STORED, sink="Locked restore points", field="lockedTb"),
                LedgerRowSpec(source=STORED, sink="Ciphertext since the attack", field="encryptedTb"),
                LedgerRowSpec(source=STORED, sink="Ordinary new data", field="newTb"),
            ],
            totals=[LedgerTotalSpec(node=STORED, side="source", field="storedTb")],
        ),
    ],
    charts=[
        ChartSpec(fields=["storedTb", "capacityTb"], unit="TB", labels=["stored", "usable capacity"]),
        ChartSpec(fields=["ratio"], unit=":1", labels=["dedupe ratio"]),
        ChartSpec(fields=["logicalTb"], unit="TB", labels=["data protected"]),
    ],
    timeline=TimelineSpec(),
)


# The replication-window scenarios (DCI-395): how long the gap was open at
# the latest sync, and where the vault's copy stands against production's.
WINDOW_VIZ = Viz(
    charts=[
        ChartSpec(fields=["gapOpenHours"], unit="h", labels=["gap open at the latest sync"]),
        ChartSpec(fields=["storedTb", "vaultTb"], unit="TB", labels=["stored on production", "held in the vault"]),
        ChartSpec(fields=["waitingTb", "windowCarriesTb"], unit="TB", labels=["waiting to cross", "one window carries"]),
    ],
    timeline=TimelineSpec(),
)
