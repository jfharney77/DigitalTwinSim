"""What the shared chart components draw for DellAlienwareOLED39.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds each ledger
node's own total to the sum of its bands on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

PANEL = "Panel power"

POWER_LEDGER = LedgerFlowSpec(
    id="panel-power",
    title="Panel power, by what spends it",
    unit="W",
    rows=[
        LedgerRowSpec(source=PANEL, sink="Light from the pixels", field="emissionWatts"),
        LedgerRowSpec(source=PANEL, sink="Electronics", field="electronicsWatts"),
        LedgerRowSpec(source=PANEL, sink="Backlight", field="backlightWatts"),
    ],
    totals=[LedgerTotalSpec(node=PANEL, side="source", field="panelWatts")],
    note="An OLED panel has no backlight, so that band is empty on every step. The watts are illustrative.",
)

CHARTS = [
    ChartSpec(
        fields=["emissionWatts", "electronicsWatts", "backlightWatts"],
        kind="stack",
        total="panelWatts",
        unit="W",
        title="Panel power on each step",
        labels=["light from the pixels", "electronics", "backlight"],
    ),
    ChartSpec(
        fields=["requestedAverageNits", "averageNits"],
        unit="nits",
        labels=["average brightness the picture asks for", "average brightness shown"],
    ),
    ChartSpec(
        fields=["peakNits", "limiterCeilingNits"],
        unit="nits",
        labels=["brightest highlight shown", "brightness limiter's ceiling"],
    ),
    ChartSpec(fields=["refreshHz"], unit="Hz", labels=["refresh rate"]),
    ChartSpec(fields=["uncompensatedSpread"], unit="nit-hours", labels=["wear spread not yet compensated"]),
    ChartSpec(fields=["wallWh"], unit="Wh", labels=["energy drawn so far"]),
]

VIZ = Viz(ledgers=[POWER_LEDGER], charts=CHARTS, timeline=TimelineSpec())
