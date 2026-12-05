"""What the shared chart components draw for DellProPrecision5.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). This trace has per-step
series but no ledger whose rows sum to a stated total on every step, so no
ledger is declared: its numbers are memory sizes and part counts."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["installedMemoryGb", "usableMemoryGb"],
        unit="GB",
        labels=["memory fitted", "memory the operating system can use"],
    ),
    ChartSpec(fields=["pagedToDiskGb"], unit="GB", labels=["paged to the SSD"]),
    ChartSpec(fields=["memorySpeedMtps"], unit="MT/s", labels=["memory speed"]),
    ChartSpec(
        fields=["partsRetired", "cfPartsRetired"],
        labels=["parts retired here", "parts retired if the memory were soldered"],
    ),
    ChartSpec(
        fields=["mainboardsReplaced", "cfMainboardsReplaced"],
        labels=["mainboards replaced here", "mainboards replaced if the memory were soldered"],
    ),
    ChartSpec(fields=["powerWatts"], unit="W", labels=["system power"]),
    ChartSpec(fields=["elapsedMinutes"], unit="min", labels=["time since the upgrade began"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())
