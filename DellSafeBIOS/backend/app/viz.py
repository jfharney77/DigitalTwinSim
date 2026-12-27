"""What the shared chart components draw for DellSafeBIOS.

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
    ChartSpec(fields=["undetectedTamperMinutes"], unit="min", labels=["time the tampering has gone undetected"]),
    ChartSpec(fields=["tamperedBytes"], unit="bytes", labels=["bytes of the BIOS image changed"]),
    ChartSpec(fields=["measurementsSent", "verdictsIssued"], unit="count", labels=["measurements sent off the PC", "verdicts issued off the PC"]),
    ChartSpec(fields=["verdictAgeMinutes"], unit="min", labels=["age of the latest verdict"]),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="verdictsDecidedOnHost",
        label="Verdicts decided on the PC itself",
        expected=0,
        unit="verdicts",
        meaning="Above zero would mean the PC judged its own firmware, which a tampered image can fake.",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(),
)
