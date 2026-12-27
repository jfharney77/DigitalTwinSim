"""What the shared chart components draw for NvidiaOmniverse: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="sourceLayersModifiedByOthers",
        label="files changed by a non-owner",
        meaning="a tool rewrote a file that belongs to another tool",
    ),
    HeroCounterSpec(
        field="fileConversions",
        label="conversions between tools",
        meaning="the scene was exported and imported again to move between tools",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
