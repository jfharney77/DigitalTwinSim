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
