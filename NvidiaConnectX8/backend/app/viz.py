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
    timeline=TimelineSpec(longest_reason="a whole 64 GB tensor sent in one step"),
)

# The registration-fails scenario: the two numbers that must stay at zero
# when the registration is refused, ahead of the twin's own.
FAILURE_VIZ = Viz(
    hero_counters=[
        HeroCounterSpec(
            field="payloadDeliveredGb",
            label="payload delivered",
            meaning="bytes moved although the memory was never registered",
            unit="GB",
        ),
        HeroCounterSpec(
            field="silentFallbacks",
            label="silent fallbacks to a copy path",
            meaning="the payload took the socket path without the application choosing it",
        ),
        HERO_COUNTERS[0],
    ],
    timeline=TimelineSpec(longest_reason="the refused registration"),
)
