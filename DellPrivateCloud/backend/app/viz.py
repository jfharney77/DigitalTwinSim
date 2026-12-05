"""What the shared chart components draw for DellPrivateCloud.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["storageTb"], unit="TB", labels=["storage pool"]),
    ChartSpec(fields=["computeUnits"], unit="servers", labels=["compute pool"]),
    ChartSpec(fields=["workloads"], unit="workloads", labels=["workloads running"]),
    ChartSpec(fields=["hypervisorsActive"], unit="hypervisors", labels=["hypervisors active"]),
    ChartSpec(fields=["controlPlanes"], unit="control planes", labels=["control planes"]),
    ChartSpec(fields=["workloadDowntimeSeconds"], unit="s", labels=["service downtime"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
