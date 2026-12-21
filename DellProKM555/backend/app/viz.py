"""What the shared chart components draw for DellProKM555.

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

KB = "Keyboard: 2 x AAA"
MOUSE = "Mouse: 1 x AA"

LEDGERS = [
    LedgerFlowSpec(
        id="keyboard-charge",
        title="The keyboard's cells, by what drew the charge",
        unit="mAh",
        rows=[
            LedgerRowSpec(source=KB, sink="Awake between keystrokes", field="kbAwakeMah"),
            LedgerRowSpec(source=KB, sink="Asleep", field="kbAsleepMah"),
            LedgerRowSpec(source=KB, sink="Keystrokes", field="kbKeystrokeMah"),
            LedgerRowSpec(source=KB, sink="Still in the cells", field="kbRemainingMah"),
        ],
        totals=[LedgerTotalSpec(node=KB, side="source", field="kbCapacityMah")],
        note=(
            "All milliamp-hours are the twin's estimates: Dell publishes no capacity and no current."
        ),
    ),
    LedgerFlowSpec(
        id="mouse-charge",
        title="The mouse's cell, by what drew the charge",
        unit="mAh",
        rows=[
            LedgerRowSpec(source=MOUSE, sink="Moving", field="mouseMovingMah"),
            LedgerRowSpec(source=MOUSE, sink="Awake and still", field="mouseIdleMah"),
            LedgerRowSpec(source=MOUSE, sink="Asleep", field="mouseAsleepMah"),
            LedgerRowSpec(source=MOUSE, sink="Lost in the boost converter", field="mouseBoostLossMah"),
            LedgerRowSpec(source=MOUSE, sink="Still in the cell", field="mouseRemainingMah"),
        ],
        totals=[LedgerTotalSpec(node=MOUSE, side="source", field="mouseCapacityMah")],
        note=(
            "Measured at the cell, which gives up two milliamp-hours for each one its 3 V rail "
            "delivers before the converter's loss. The ledger follows the first AA and stops "
            "when it is spent. Estimates."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        fields=["kbRemainingPct", "mouseRemainingPct"],
        unit="%",
        labels=["keyboard cells left", "mouse cell left"],
    ),
    ChartSpec(
        fields=["kbAverageUa", "mouseAverageUa"],
        unit="µA",
        labels=["keyboard average since day 0", "mouse average since day 0"],
    ),
]

HERO_COUNTERS = [
    HeroCounterSpec(
        field="unaccountedMah",
        label="milliamp-hours unaccounted for",
        expected=0,
        unit="mAh",
        meaning="charge left a cell that neither ledger can place",
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="The working day is the step the twin exists to show: eight hours awake against 10,000 keystrokes.",
    ),
)
