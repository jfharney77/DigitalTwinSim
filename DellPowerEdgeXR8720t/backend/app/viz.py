"""What the shared chart components draw for DellPowerEdgeXR8720t.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: it carries sled power, fan speed and counts."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["sled power"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
    ChartSpec(fields=["coresOnline"], labels=["cores online"]),
    ChartSpec(fields=["fronthaulLinksUp"], labels=["fronthaul links up"]),
    ChartSpec(fields=["sectorsOnAir"], labels=["sectors on air"]),
    ChartSpec(fields=["unsyncedSectors"], labels=["sectors transmitting without a locked clock"]),
    ChartSpec(fields=["acceleratorCards"], labels=["accelerator cards"]),
    ChartSpec(fields=["elapsedSeconds"], unit="s", labels=["time since power was applied"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
