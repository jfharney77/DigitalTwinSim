"""What the shared chart components draw for DellPowerEdgeR9810.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The hero counters are the two the twin exists to hold at zero, each beside
the same count for the two-socket build the engine runs the same workload
through (the ``cf`` fields of every step)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    TimelineSpec,
    Viz,
)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="crossSocketAccessesM",
        label="Cross-socket memory accesses",
        unit="M",
        meaning="a thread read memory that sits on another socket",
        counterfactual_field="cfCrossSocketAccessesM",
        counterfactual_label="two-socket build",
    ),
    HeroCounterSpec(
        field="interSocketLinks",
        label="Inter-socket links",
        unit="links",
        meaning="the machine has a second socket to reach",
        counterfactual_field="cfInterSocketLinks",
        counterfactual_label="two-socket build",
    ),
]

CHARTS = [
    ChartSpec(
        fields=["memoryAccessesM", "cfCrossSocketAccessesM"],
        unit="M accesses",
        title="Memory accesses, and how many a two-socket build would send across",
        labels=["memory accesses", "cross-socket in a two-socket build"],
    ),
    ChartSpec(fields=["cfCrossSocketPercent"], unit="%", labels=["cross-socket share in a two-socket build"]),
    ChartSpec(fields=["channelsTrained"], unit="channels", labels=["memory channels trained"]),
    ChartSpec(fields=["memoryAllocatedGb"], unit="GB", labels=["memory allocated"]),
    ChartSpec(fields=["threadsPlaced"], unit="threads", labels=["threads placed"]),
    ChartSpec(fields=["powerWatts"], unit="W", labels=["server power"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed"]),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, charts=CHARTS, timeline=TimelineSpec())
