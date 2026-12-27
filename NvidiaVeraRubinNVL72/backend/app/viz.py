"""What the shared chart components draw for NvidiaVeraRubinNVL72: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="internalCablesInTray",
        label="cables inside the tray",
        meaning="a cable was routed inside the tray",
        counterfactual_field="cfInternalCables",
        counterfactual_label="same modules, cabled",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason="verifying every mate"),
)
