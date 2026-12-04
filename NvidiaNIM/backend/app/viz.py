"""What the shared chart components draw for NvidiaNIM: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="applicationCodeChanges",
        label="application code changes",
        meaning="the application had to change its request for a different host",
    ),
    HeroCounterSpec(
        field="bytesDownloadedOnRestart",
        label="bytes downloaded on restart",
        meaning="a restart fetched the model again instead of reading the host cache",
        unit="bytes",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
