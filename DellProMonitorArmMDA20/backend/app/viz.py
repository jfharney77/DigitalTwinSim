"""What the shared chart components draw for DellProMonitorArmMDA20.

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

CLAMP = "Moment on the clamp"

LEDGERS = [
    LedgerFlowSpec(
        id="clamp-moment",
        title="The moment on the clamp, by what makes it",
        unit="N·m",
        rows=[
            LedgerRowSpec(source="Monitors", sink=CLAMP, field="monitorMomentNm"),
            LedgerRowSpec(source="The arms' own weight", sink=CLAMP, field="armMomentNm"),
        ],
        totals=[LedgerTotalSpec(node=CLAMP, side="sink", field="poleMomentNm")],
        note=(
            "Each weight times its distance from the post. Reach (0.55 m at "
            "full) and arm mass (2 kg each) are the twin's estimates. Monitor "
            "weights are Dell's."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["poleMomentNm"],
        unit="N·m",
        labels=["moment on the clamp"],
    ),
    ChartSpec(
        fields=["monitorsHolding", "monitorsDrifting"],
        kind="stack",
        total="monitorsMounted",
        unit="monitors",
        title="Mounted monitors on each step",
        labels=["holding", "drifting"],
    ),
    ChartSpec(
        fields=["clampForceN"],
        unit="N",
        labels=["couple across the clamp plate (estimated plate)"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="monitorsDrifting",
        label="monitors drifting",
        expected=0,
        unit="monitors",
        meaning="a mounted monitor is further from its arm's tension setting than friction holds",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The step where the tension is set to the monitor is the one the twin exists to show.",
    ),
)
