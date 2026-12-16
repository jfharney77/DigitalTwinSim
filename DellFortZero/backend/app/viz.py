"""What the shared chart components draw for DellFortZero.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace carries per-step
series, each with a unit, and no ledger whose rows sum to a stated total, so
there are charts and no ledger flow. A field that never changes over the
trace is printed as text, not drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["trustScore"], unit="%", labels=["confidence in this request"]),
    ChartSpec(fields=["trustTtlSeconds"], unit="s", labels=["grant remaining"]),
    ChartSpec(fields=["verifications"], unit="checks", labels=["verifications so far"]),
    ChartSpec(fields=["resourcesReachable"], unit="resources", labels=["resources reachable"]),
    ChartSpec(fields=["implicitTrustGrants"], unit="grants", labels=["implicit trust grants"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())

#: The engine-down scenario's charts (app/scenarios.py).
OUTAGE_VIZ = Viz(
    charts=[
        ChartSpec(fields=["sessionsLive"], unit="sessions", labels=["sessions with a live grant"]),
        ChartSpec(fields=["implicitTrustGrants"], unit="grants", labels=["implicit trust grants"]),
        ChartSpec(fields=["engineGrantsIssued"], unit="grants", labels=["grants the engine has issued"]),
        ChartSpec(fields=["trustTtlSeconds"], unit="s", labels=["longest grant remaining"]),
    ],
    timeline=TimelineSpec(),
)
