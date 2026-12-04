"""What the shared chart components draw for NvidiaQuantumXPhotonics: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="pluggableTransceivers",
        label="pluggable transceivers",
        meaning="an optical module is plugged into the front of the switch",
        counterfactual_field="cfPluggableTransceivers",
        counterfactual_label="pluggable switch",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
