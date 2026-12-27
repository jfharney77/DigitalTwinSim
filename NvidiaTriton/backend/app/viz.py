"""What the shared chart components draw for NvidiaTriton: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="requestsDropped",
        label="requests dropped",
        meaning="a request arrived and was never served",
        # The same count for the copy of the model with batching off, which
        # the trace already carries on every step.
        counterfactual_field="singleRequestsDropped",
        counterfactual_label="batching off",
    ),
    HeroCounterSpec(
        field="maxQueueDelayExceeded",
        label="held by the batcher past the delay",
        meaning="the batcher held a request longer than its configured delay",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="a lone request held while the GPU sits free"),
)

# The failure scenario's trace (app/overflow.py) draws the same two counters;
# its longest step is a different one.
OVERFLOW_VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the first request refused by a full queue"),
)
