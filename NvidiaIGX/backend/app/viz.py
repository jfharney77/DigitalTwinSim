"""What the shared chart components draw for NvidiaIGX: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="safetyActionsDependingOnAiStack",
        label="safety actions depending on the AI stack",
        meaning="a hung AI stack could keep a safety action from happening",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the heartbeat window: the wait before a separate watcher can be sure the AI stack has hung"),
)

# The failure scenario's trace (app/smcusilent.py) draws the same counter;
# its longest step is a different one.
SILENT_VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the wait for three missed refreshes of the run permit"),
)
