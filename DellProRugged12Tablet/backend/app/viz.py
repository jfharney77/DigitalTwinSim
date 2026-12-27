"""What the shared chart components draw for DellProRugged12Tablet.

Declarations only: every value is read from the trace by field name, and
``tests/test_viz.py`` holds them to the trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

SHELL = "Shell"

LEDGER = LedgerFlowSpec(
    id="heat",
    title="Every watt into the shell leaves through its surface",
    unit="W",
    rows=[
        LedgerRowSpec(source="Sun", sink=SHELL, field="solarW"),
        LedgerRowSpec(source="Processor", sink=SHELL, field="cpuW"),
        LedgerRowSpec(source="Backlight", sink=SHELL, field="backlightW"),
        LedgerRowSpec(source="Platform", sink=SHELL, field="platformW"),
    ],
    totals=[LedgerTotalSpec(node=SHELL, side="sink", field="heatInW")],
)

CHARTS = [
    ChartSpec(
        fields=["solarW", "cpuW", "backlightW", "platformW"],
        kind="stack",
        total="heatInW",
        unit="W",
        title="Heat into the shell, by source",
        labels=["sun", "processor", "backlight", "platform"],
    ),
    ChartSpec(
        fields=["convectionW", "radiationW"],
        kind="stack",
        total="heatOutW",
        unit="W",
        title="Heat out of the shell",
        labels=["convection", "radiation"],
    ),
    ChartSpec(fields=["shellC"], unit="°C", labels=["shell temperature"]),
    ChartSpec(fields=["nitsGiven"], unit="nits", labels=["screen brightness"]),
    ChartSpec(fields=["acr"], unit="", labels=["ambient contrast ratio"]),
    ChartSpec(fields=["cpuW"], unit="W", labels=["processor watts"]),
    ChartSpec(fields=["batteryWhLeft"], unit="Wh", labels=["battery left"]),
]

VIZ = Viz(ledgers=[LEDGER], charts=CHARTS, timeline=TimelineSpec())
