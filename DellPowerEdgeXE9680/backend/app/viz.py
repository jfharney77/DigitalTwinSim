"""What the shared chart components draw for DellPowerEdgeXE9680.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: it carries whole-server power and two counts."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
    ChartSpec(fields=["gpusInDomain"], labels=["GPUs in the NVLink domain"]),
    ChartSpec(fields=["nicsUp"], labels=["network cards up"]),
    ChartSpec(fields=["elapsedSeconds"], unit="s", labels=["time since power was applied"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
