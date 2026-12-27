"""What the shared chart components draw for NvidiaGeForceNOW: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="framesPastDeadline",
        label="frames past deadline",
        meaning="a frame reached the screen after its slot",
    ),
    HeroCounterSpec(
        field="gameDataOnDeviceGb",
        label="game data on the device",
        meaning="the game was installed on the device",
        unit="GB",
        # A local gaming PC keeps on the device what this stream keeps in
        # the data center: the same placements, routed the other way.
        counterfactual_field="gameDataInCloudGb",
        counterfactual_label="local gaming PC",
    ),
    HeroCounterSpec(
        field="renderWattsAtDevice",
        label="rendering watts at the device",
        meaning="the device was doing the rendering",
        unit="W",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
