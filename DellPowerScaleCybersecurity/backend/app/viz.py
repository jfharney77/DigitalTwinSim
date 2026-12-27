"""What the shared chart components draw for DellPowerScaleCybersecurity.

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

ENCRYPTED = "Files encrypted"

LEDGERS = [
    LedgerFlowSpec(
        id="files",
        title="Every encrypted file is counted, then restored",
        unit="files",
        rows=[
            LedgerRowSpec(source=ENCRYPTED, sink="Awaiting restore", field="filesAwaitingRestore"),
            LedgerRowSpec(source=ENCRYPTED, sink="Restored from the event snapshot", field="filesRestoredFromEventSnapshot"),
            LedgerRowSpec(source=ENCRYPTED, sink="Restored from a scheduled snapshot", field="filesRestoredFromScheduledSnapshot"),
        ],
        totals=[LedgerTotalSpec(node=ENCRYPTED, side="source", field="filesEncrypted")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["filesAwaitingRestore", "filesRestoredFromEventSnapshot", "filesRestoredFromScheduledSnapshot"],
        kind="stack",
        total="filesEncrypted",
        unit="files",
        title="Encrypted files, by what has happened to them",
        labels=["awaiting restore", "restored from the event snapshot", "restored from a scheduled snapshot"],
    ),
    ChartSpec(fields=["usersWithAccess"], unit="users", labels=["users with access"]),
    ChartSpec(fields=["protectiveSnapshots"], unit="snapshots", labels=["protective snapshots taken"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="unaffectedUsersInterrupted",
        label="Other users interrupted",
        expected=0,
        unit="users",
        meaning="Above zero would mean cutting off the stolen account also stopped someone who had done nothing.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)

# The stolen-administrator variant adds one line: files back from the vault.
ADMIN_VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[
        LEDGERS[0].model_copy(update={"rows": [
            *LEDGERS[0].rows,
            LedgerRowSpec(source=ENCRYPTED, sink="Restored from the vault", field="filesRestoredFromVault"),
        ]}),
    ],
    charts=[
        CHARTS[0].model_copy(update={
            "fields": [*CHARTS[0].fields, "filesRestoredFromVault"],
            "labels": [*CHARTS[0].labels, "restored from the vault"],
        }),
        *CHARTS[1:],
    ],
    timeline=TimelineSpec(),
)
