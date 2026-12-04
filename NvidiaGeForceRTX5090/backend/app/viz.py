"""What the shared chart components draw for NvidiaGeForceRTX5090: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="wattsDrawnAboveSensedLimit",
        label="drawn above the sensed limit",
        meaning="the card drew more than the cable's sense pins said it could carry",
        unit="W",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the hours at full power across six pins nobody measures one by one"),
)
