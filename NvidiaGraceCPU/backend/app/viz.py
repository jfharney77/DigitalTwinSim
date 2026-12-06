"""What the shared chart components draw for NvidiaGraceCPU: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, TimelineSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="dimmSlots",
        label="DIMM slots",
        meaning="the memory sat in sockets instead of on the module",
        counterfactual_field="cfDimmSlots",
        counterfactual_label="with DIMMs",
    ),
]

# The playback note's own words for why the longest step is long.
VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    timeline=TimelineSpec(longest_reason=(
        "replacing a whole module to cure one memory fault, which is the "
        "twin's what-if: NVIDIA's datasheet says no field memory service is needed"
    )),
)
