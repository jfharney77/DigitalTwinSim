"""What the shared chart components draw for NvidiaGeForceRTX5090: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="wattsDrawnAboveSensedLimit",
        label="sustained watts above the sensed limit",
        meaning="averaged over a second, the card drew more than the cable's sense pins said it could carry",
        unit="W",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the hours at full power across six pins nobody measures one by one"),
)

# The half-seated-connector scenario: the same counter, read against the
# sense table's own counterfactual (a card that ignored the pins).
FAILURE_VIZ = Viz(
    hero_counters=[
        HeroCounterSpec(
            field="wattsDrawnAboveSensedLimit",
            label="sustained watts above the sensed limit",
            meaning="the card drew through a plug whose sense pins said no power",
            unit="W",
            counterfactual_field="ignoredAboveLimitWatts",
            counterfactual_label="a card that ignored the pins",
        ),
    ],
    timeline=TimelineSpec(longest_reason="the boot that does not happen"),
)

# The supply scenarios: the sustained counter beside the same step read as an
# instant, which is the number the supply has to deliver.
PSU_VIZ = Viz(
    hero_counters=[
        HeroCounterSpec(
            field="wattsDrawnAboveSensedLimit",
            label="sustained watts above the sensed limit",
            meaning="averaged over a second, the connector carried more than the limit",
            unit="W",
            counterfactual_field="instantWattsAboveLimit",
            counterfactual_label="read at the instant of the peak",
        ),
    ],
    timeline=TimelineSpec(longest_reason="one millisecond, held on screen so it can be read"),
)
