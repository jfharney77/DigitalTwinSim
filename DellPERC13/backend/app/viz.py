"""What the shared chart components draw for DellPERC13.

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

ACKED = "Acknowledged writes"

LEDGERS = [
    LedgerFlowSpec(
        id="writes",
        title="Where every acknowledged write is",
        unit="writes",
        rows=[
            LedgerRowSpec(source=ACKED, sink="On the drives", field="writesOnDrives"),
            LedgerRowSpec(source=ACKED, sink="In the cache", field="writesInCache"),
            LedgerRowSpec(source=ACKED, sink="Saved to flash", field="writesInFlash"),
            LedgerRowSpec(source=ACKED, sink="Lost", field="acknowledgedWritesLost"),
        ],
        totals=[LedgerTotalSpec(node=ACKED, side="source", field="writesAcknowledged")],
    ),
]

CHARTS = [
    ChartSpec(
        fields=["writesOnDrives", "writesInCache", "writesInFlash", "acknowledgedWritesLost"],
        kind="stack",
        total="writesAcknowledged",
        unit="writes",
        title="Acknowledged writes, by where they are held",
        labels=["on the drives", "in the cache", "saved to flash", "lost"],
    ),
    ChartSpec(fields=["packJoules"], unit="J", labels=["energy in the pack"]),
    ChartSpec(fields=["exposedMb"], unit="MiB", labels=["acknowledged data held only by the controller"]),
    ChartSpec(fields=["savePercent"], unit="%", labels=["cache saved to flash"]),
    ChartSpec(fields=["unackedWritesDropped"], unit="writes", labels=["unacknowledged writes dropped at the cut"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="acknowledgedWritesLost",
        label="Acknowledged writes lost",
        expected=0,
        unit="writes",
        meaning="Above zero would mean the controller told the host a write was done and then could not produce it.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
