"""What the shared chart components draw for NvidiaRunAI: its hero counters.

Declarations only: every value the frontend draws is read from the trace
by the field names given here (see ``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import HeroCounterSpec, Viz

HERO_COUNTERS = [
    HeroCounterSpec(
        field="gpusIdleWhileJobsWait",
        label="idle GPUs a waiting job would fit on",
        meaning="a GPU sat idle while a job that fits was waiting",
    ),
    HeroCounterSpec(
        field="guaranteesViolated",
        label="guarantees violated",
        meaning="a team waited inside its own quota with nothing being freed for it",
    ),
]

VIZ = Viz(hero_counters=HERO_COUNTERS)
