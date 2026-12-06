"""What the shared chart components draw for NvidiaGSync: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="tornFrames",
        label="torn frames, in range",
        meaning="a frame inside the twin's illustrative 48 to 360 Hz range was shown in two pieces",
    ),
    HeroCounterSpec(
        field="msWaitedForRefresh",
        label="waited for a refresh, in range",
        meaning="a finished frame inside the twin's illustrative 48 to 360 Hz range waited for the display",
        unit="ms",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
