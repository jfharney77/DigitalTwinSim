"""What the shared chart components draw for NvidiaMIG: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="neighboursDisturbed",
        label="neighbours disturbed",
        meaning="a tenant lost work to a neighbour's load or fault",
        counterfactual_field="cfNeighboursDisturbed",
        counterfactual_label="time-slicing",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="instance 2 working through a backlog its idle neighbours cannot help with"),
)

# The power scenario's longest step is the capped one.
POWER_VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="every instance running slower under one power cap"),
)
