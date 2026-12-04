"""What the shared chart components draw for NvidiaReflex: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="msWaitingInRenderQueue",
        label="waiting in render queue",
        meaning="a finished frame stood in the render queue before the GPU took it",
        unit="ms",
        counterfactual_field="cfMsWaitingInRenderQueue",
        counterfactual_label="Reflex off",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the GPU render, which Reflex does not shorten"),
)
