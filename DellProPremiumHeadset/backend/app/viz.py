"""What the shared chart components draw for DellProPremiumHeadset.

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

SUPPLIED = "Full pack and dock"

LEDGERS = [
    LedgerFlowSpec(
        id="day-charge",
        title="The charge put in, by where it is now",
        unit="mAh",
        rows=[
            LedgerRowSpec(source=SUPPLIED, sink="Still in the pack", field="chargeMah"),
            LedgerRowSpec(source=SUPPLIED, sink="Spent listening", field="listenMah"),
            LedgerRowSpec(source=SUPPLIED, sink="Spent on calls", field="talkMah"),
        ],
        totals=[LedgerTotalSpec(node=SUPPLIED, side="source", field="suppliedMah")],
        note=(
            "750 mAh and the dock's 112.5 mAh are Dell's figures. The split is Dell's "
            "currents on the twin's assumed day."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["chargeMah"],
        unit="mAh",
        labels=["charge in the pack"],
    ),
    ChartSpec(
        fields=["chargeMah", "listenMah", "talkMah"],
        kind="stack",
        total="suppliedMah",
        unit="mAh",
        title="The ledger on each step",
        labels=["still in the pack", "spent listening", "spent on calls"],
    ),
    ChartSpec(
        fields=["currentMa"],
        unit="mA",
        labels=["average current out of the pack (Dell's capacity over Dell's hours)"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="ledgerGapMah",
        label="ledger gap",
        expected=0,
        unit="mAh",
        meaning="the charge counted step by step and the charge the hours account for disagree",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The first call is the step the twin exists to show: the same hour costs more than twice what music did.",
    ),
)
