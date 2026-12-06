"""What the shared chart components draw for DellPowerEdgeR6715.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``). The stacked chart is the slot
ledger: first slots filled, second slots filled and slots empty sum to the
24 slots on every step, which ``assert_viz`` checks before it is drawn."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["capacityGb"], unit="GB", labels=["memory capacity"]),
    ChartSpec(
        fields=["bandwidthGbps"],
        unit="GB/s",
        labels=["bandwidth ceiling (channels x MT/s x 8 bytes)"],
    ),
    ChartSpec(fields=["busMts"], unit="MT/s", labels=["memory bus speed"]),
    ChartSpec(fields=["channelsPopulated"], labels=["channels with a DIMM"]),
    ChartSpec(
        kind="stack",
        title="The 24 slots",
        fields=["firstSlotsFilled", "secondSlotsFilled", "slotsEmpty"],
        labels=["first slot on a channel, filled", "second slot on a channel, filled", "empty"],
        total="slotsTotal",
    ),
]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="Every slot full: the build the twin exists to weigh against twelve DIMMs.",
    ),
)
