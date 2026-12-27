"""What the shared chart components draw for DellPowerProtectOne.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: its numbers are counters for this platform and
for the separately deployed pair."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["manualHandoffs", "cfHandoffs"],
        labels=["manual handoffs here", "manual handoffs with two separate products"],
    ),
    ChartSpec(
        fields=["consolesTouched", "cfConsoles"],
        labels=["consoles touched here", "consoles touched with two separate products"],
    ),
    ChartSpec(fields=["assetsDiscovered", "assetsProtected"], labels=["assets discovered", "assets protected"]),
    ChartSpec(fields=["storageUnits"], labels=["storage units"]),
    ChartSpec(fields=["policyRevision"], labels=["policy revision"]),
    ChartSpec(fields=["anomaliesFlagged"], labels=["anomalies flagged"]),
    ChartSpec(fields=["elapsedMinutes"], unit="min", labels=["time since setup began"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
