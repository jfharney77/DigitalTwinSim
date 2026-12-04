"""What the shared chart components draw for NvidiaDLSS.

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

HERO_COUNTERS = [
    HeroCounterSpec(
        field="pixelsUnaccounted",
        label="pixels unaccounted",
        meaning="a displayed pixel was neither rendered, upscaled nor generated",
    ),
]

PANEL = "Displayed"

PIXEL_LEDGER = LedgerFlowSpec(
    id="pixels",
    title="One second of displayed pixels, by where each came from",
    unit="px",
    rows=[
        LedgerRowSpec(source="Rendered", sink=PANEL, field="renderedPixels"),
        LedgerRowSpec(source="Upscaled", sink=PANEL, field="upscaledPixels"),
        LedgerRowSpec(source="Generated", sink=PANEL, field="generatedPixels"),
    ],
    totals=[LedgerTotalSpec(node=PANEL, side="sink", field="displayedPixels")],
)

CHARTS = [
    ChartSpec(
        fields=["renderedPixels", "upscaledPixels", "generatedPixels"],
        kind="stack",
        total="displayedPixels",
        unit="px",
        title="Displayed pixels a second",
        labels=["rendered", "upscaled", "generated"],
    ),
    ChartSpec(fields=["displayedHz", "inputSampleHz"], unit="Hz", labels=["picture shown", "input read"]),
    ChartSpec(fields=["modelVramMb"], unit="MB", labels=["video memory held by the models"]),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[PIXEL_LEDGER],
    charts=CHARTS,
    # The playback note's own words for why the longest step is long.
    timeline=TimelineSpec(longest_reason="the latency step, because that is the part of this a player waits through"),
)
