"""What the shared chart components draw for DellPowerEdgeR770AP.

Declarations only: every value is read from the trace by field name
(``twinkit.viz``). The stack is the slot ledger, filled plus empty = 24 on
every step, which ``assert_viz`` checks before it is drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["capacityGb"], unit="GB", labels=["memory capacity"]),
    ChartSpec(
        fields=["peakGbpsPerSocket", "deliveredGbps"],
        unit="GB/s",
        labels=["ceiling a socket (channels x MT/s x 8 bytes)", "delivered on socket 1 (estimate-based)"],
    ),
    ChartSpec(fields=["coresActive"], labels=["cores on the triad"]),
    ChartSpec(fields=["gbpsPerCore", "r770GbpsPerCore"], unit="GB/s", labels=["ceiling a core, R770AP", "ceiling a core, R770"]),
    ChartSpec(
        kind="stack",
        title="The 24 slots",
        fields=["slotsFilled", "slotsEmpty"],
        labels=["filled (one DIMM, one channel)", "empty"],
        total="slotsTotal",
    ),
]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="Trained: the step that sets the AP's ceiling a socket and a core against the R770's.",
    ),
)
