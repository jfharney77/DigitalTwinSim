"""What the shared chart components draw for DellPro5WirelessHeadset.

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

RATED = "Rated capacity"

LEDGERS = [
    LedgerFlowSpec(
        id="pack-capacity",
        title="The pack's 750 mAh, by what became of it",
        unit="mAh",
        rows=[
            LedgerRowSpec(source=RATED, sink="Still holds", field="capacityMah"),
            LedgerRowSpec(source=RATED, sink="Lost to cycling", field="cycleFadeMah"),
            LedgerRowSpec(source=RATED, sink="Lost to age", field="calendarFadeMah"),
        ],
        totals=[LedgerTotalSpec(node=RATED, side="source", field="ratedMah")],
        note=(
            "750 mAh is Dell's figure. The two losses are the twin's estimate: 0.04 % "
            "per full cycle and 2.5 % a year, on an assumed week. Dell publishes no fade figure."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["capacityPct"],
        unit="%",
        labels=["capacity left (estimate)"],
    ),
    ChartSpec(
        fields=["capacityMah", "cycleFadeMah", "calendarFadeMah"],
        kind="stack",
        total="ratedMah",
        unit="mAh",
        title="The pack in the bay on each step",
        labels=["still holds", "lost to cycling", "lost to age"],
    ),
    ChartSpec(
        fields=["listenAncOffH", "talkAncOnH"],
        unit="h",
        labels=["listening on a full charge, ANC off", "talk on a full charge, ANC on"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="headsetsReplaced",
        label="headsets replaced for a battery",
        expected=0,
        unit="headsets",
        meaning="a worn pack took the whole headset with it",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The step where the pack comes out and the headset stays is the one the twin exists to show.",
    ),
)
