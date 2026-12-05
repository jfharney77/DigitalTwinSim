"""What the shared chart components draw for DellOpenManageEnterprise.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["serversServing"], unit="servers", labels=["servers serving"]),
    ChartSpec(fields=["updatesStaged"], unit="updates", labels=["updates in job queues"]),
    ChartSpec(fields=["packagesWritten"], unit="packages", labels=["packages sent so far"]),
    ChartSpec(fields=["plannedReboots"], unit="reboots", labels=["planned reboots"]),
    ChartSpec(fields=["unplannedReboots"], unit="reboots", labels=["unplanned reboots"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
