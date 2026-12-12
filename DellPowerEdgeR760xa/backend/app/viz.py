"""What the shared chart components draw for DellPowerEdgeR760xa.

Declarations only: every value the frontend draws is read from the trace by
the field names given here (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import ChartSpec, HeroCounterSpec, TimelineSpec, Viz

CHARTS = [
    ChartSpec(fields=["processorInletAboveRoomC"], unit="K", labels=["added to processor inlet"]),
    ChartSpec(fields=["frontGpuWatts"], unit="W", labels=["front GPU power"]),
    ChartSpec(fields=["gpuZoneCfm"], unit="CFM", labels=["GPU-zone airflow (estimate)"]),
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
]

HERO = [
    HeroCounterSpec(
        field="processorInletAboveRoomC",
        label="added to the processors' inlet air",
        unit="K",
        expected=0,
        meaning="Above zero, the front cards are warming the air the processors and memory breathe.",
    ),
]

VIZ = Viz(hero_counters=HERO, charts=CHARTS, timeline=TimelineSpec())
