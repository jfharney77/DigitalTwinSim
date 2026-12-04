"""What the shared chart components draw for NvidiaConnectX8: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="hostMemoryCopies",
        label="host-memory copies per byte",
        meaning="the data passed through host RAM on its way between the GPUs",
        counterfactual_field="cfHostMemoryCopies",
        counterfactual_label="socket path",
    ),
    HeroCounterSpec(
        field="kernelCrossingsPerMessage",
        label="kernel crossings per message",
        meaning="every message paid for a system call",
        counterfactual_field="cfKernelCrossingsPerMessage",
        counterfactual_label="socket path",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="pinning and registering the memory"),
)
