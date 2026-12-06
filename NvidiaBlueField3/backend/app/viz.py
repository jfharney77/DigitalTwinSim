"""What the shared chart components draw for NvidiaBlueField3: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="hostCoresSpentOnInfrastructure",
        label="host cores spent on infrastructure",
        meaning="an infrastructure task is running on the tenant's processor",
    ),
    HeroCounterSpec(
        field="policyChangesFromHost",
        label="policy changes from the host",
        meaning="root on the host rewrote the operator's network policy",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="the card being power cycled so the Zero Trust restriction takes effect, which starts the DPU a second time while the host is still off"),
)
