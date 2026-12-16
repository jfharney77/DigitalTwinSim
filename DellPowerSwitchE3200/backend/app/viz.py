"""What the shared chart components draw for DellPowerSwitchE3200.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["switch power, PoE included"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
    ChartSpec(fields=["dataRateGbps"], unit="Gb/s", labels=["traffic forwarded"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())

RELOAD_VIZ = Viz(
    charts=[
        ChartSpec(fields=["devicesUp"], unit="", labels=["devices working"]),
        ChartSpec(fields=["powerWatts"], unit="W", labels=["switch power, PoE included"]),
        ChartSpec(fields=["dataRateGbps"], unit="Gb/s", labels=["traffic forwarded"]),
    ],
    timeline=TimelineSpec(),
)
