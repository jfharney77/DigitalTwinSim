"""What the shared chart components draw for DellPowerEdgeR7725.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: the two memory tiers hold the workload, but the
trace states no total for them to sum to."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["memoryOnlineGb"], unit="GB", labels=["memory online"]),
    ChartSpec(
        fields=["residentDimmGb", "residentCxlGb"],
        unit="GB",
        labels=["workload memory in the DIMMs", "workload memory in CXL"],
    ),
    ChartSpec(fields=["hotInCxlGb"], unit="GB", labels=["hot pages sitting in CXL memory"]),
    ChartSpec(fields=["migratedGb"], unit="GB", labels=["moved between tiers so far"]),
    ChartSpec(fields=["cxlAccessPercent"], unit="%", labels=["accesses served from CXL memory"]),
    ChartSpec(fields=["meanAccessNs"], unit="ns", labels=["mean access latency"]),
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
    ChartSpec(fields=["swappedToDiskGb"], unit="GB", labels=["swapped to disk"]),
    ChartSpec(fields=["applicationChanges"], labels=["application changes"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
