"""What the shared chart components draw for DellPowerEdgeHS5610.

Declarations only (``twinkit.viz``): every value is read from the trace by
field name. Nested build fields are flattened by the engine's response into
top-level numbers so the shared charts can read them."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(
        fields=["rearEntries", "coldEntries"],
        labels=["hot-aisle entries, rear-I/O build", "hot-aisle entries, cold-aisle build"],
    ),
    ChartSpec(
        fields=["rearExhaustC"],
        unit="C",
        labels=["this server's exhaust (illustrative 800 W, 80 CFM)"],
    ),
]

VIZ = Viz(
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="Power back: the step where the two builds' hot-aisle counts part for good.",
    ),
)

PSU_VIZ = Viz(
    charts=[
        ChartSpec(
            fields=["rearEntries", "walkEntries", "stayEntries"],
            labels=["hot-aisle entries, rear-I/O", "hot-aisle entries, walk round", "hot-aisle entries, stay in front"],
        ),
        ChartSpec(
            fields=["rearDowntime", "walkDowntime", "stayDowntime"],
            labels=["downtime minutes, rear-I/O", "downtime minutes, walk round", "downtime minutes, stay in front"],
        ),
    ],
    timeline=TimelineSpec(longest_reason="The step where the three options part."),
)
