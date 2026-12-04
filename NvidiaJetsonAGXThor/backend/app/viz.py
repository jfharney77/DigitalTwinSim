"""What the shared chart components draw for NvidiaJetsonAGXThor: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="deadlinesMissed",
        label="deadlines missed",
        meaning="the control cycle finished after its period had ended",
        counterfactual_field="cfDeadlinesMissed",
        counterfactual_label="offloaded",
    ),
    HeroCounterSpec(
        field="networkHopsInLoop",
        label="network hops in the loop",
        meaning="a network link sits inside the control loop",
        counterfactual_field="cfNetworkHops",
        counterfactual_label="offloaded",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the model's action head on the GPU, because that is where the period goes"),
)
