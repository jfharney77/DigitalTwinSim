"""What the shared chart components draw for DellPowerEdgeR5715.

Declarations only (``twinkit.viz``): the hero counter that exists to be zero,
the processor's cores split into busy and idle, and the stage's rate."""

from __future__ import annotations

from twinkit.viz import ChartSpec, HeroCounterSpec, TimelineSpec, Viz

HERO = [
    HeroCounterSpec(
        field="cpuBoundStages",
        label="stages the processor limits",
        expected=0,
        meaning=(
            "Anything above 0 would mean ingest, restore or verify ran at the processor's pace "
            "and a larger processor would shorten it."
        ),
    ),
]

CHARTS = [
    ChartSpec(fields=["rateMbs"], unit="MB/s", labels=["stored chunks moving"]),
    ChartSpec(fields=["cpuBusyCores", "cpuIdleCores"], unit="cores", labels=["cores busy", "cores idle"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "The step the twin lingers on is the middle of the verify, where the processor waits for the "
        "disks. The playback clock is only pacing: the story's own times are in each step."
    ),
)

VIZ = Viz(hero_counters=HERO, charts=CHARTS, timeline=TIMELINE)
