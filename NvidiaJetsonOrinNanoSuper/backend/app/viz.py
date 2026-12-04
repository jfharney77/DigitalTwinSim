"""What the shared chart components draw for NvidiaJetsonOrinNanoSuper: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="hardwareChanged",
        label="hardware changed",
        meaning="a part was swapped to get the extra speed",
    ),
    HeroCounterSpec(
        field="wattsOverModeBudget",
        label="over the mode's budget",
        meaning="the module drew more than its power mode allows",
        unit="W",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
