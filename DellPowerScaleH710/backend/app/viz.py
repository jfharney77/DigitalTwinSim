"""What the shared chart components draw for DellPowerScaleH710.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds them to the
trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    TimelineSpec,
    Viz,
)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="pathChanges",
        label="path changes",
        expected=0,
        meaning="the file got a new address when it changed pool",
        counterfactual_field="cfPathChanges",
        counterfactual_label="a separate system per tier",
    ),
]

CHARTS = [
    ChartSpec(
        fields=["readMbps"],
        unit="MB/s",
        title="Read ceiling of the pool holding the file (illustrative)",
        labels=["read ceiling"],
    ),
    ChartSpec(
        fields=["diskCeilingMbps", "cpuCeilingMbps"],
        unit="MB/s",
        title="Disk and processor ceilings of that pool (illustrative)",
        labels=["disk ceiling", "processor ceiling"],
    ),
    ChartSpec(fields=["readsPerDay"], unit="reads/day", labels=["reads per day"]),
    ChartSpec(fields=["movesDone"], unit="", labels=["policy moves"]),
    ChartSpec(
        fields=["flashUsedTb", "h710UsedTb", "a310UsedTb"],
        kind="stack",
        total="usedTb",
        unit="TB",
        title="Used capacity by pool: a move changes the split, never the sum",
        labels=["flash pool", "H710 pool", "A310 pool"],
    ),
]

VIZ = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[],
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="six months on the H710 pool with no read, until the access-time rule matches",
    ),
)

#: The ``atime-off`` scenario draws the same charts, plus the gap between what
#: the cluster recorded and what happened.
VIZ_ATIME_OFF = Viz(
    hero_counters=HERO_COUNTERS,
    ledgers=[],
    charts=[
        CHARTS[0],
        ChartSpec(
            fields=["recordedDaysSinceAccess", "trueDaysSinceAccess"],
            unit="days",
            title="Days since the last read: what the cluster recorded and what happened",
            labels=["days since last read, recorded", "days since last read, true"],
        ),
        *CHARTS[1:],
    ],
    timeline=TimelineSpec(
        longest_reason="months on the H710 pool, read every day, while the cluster records none of it",
    ),
)

