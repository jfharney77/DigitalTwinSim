"""What the shared chart components draw for DellProPrecision7R1.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The session carries per-step series on both sides of the link and no ledger
that sums, so the two hero counters (what stays at zero at the desk) and
the charts (what climbs in the rack) carry the claim."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    TimelineSpec,
    Viz,
)

HERO_COUNTERS = [
    HeroCounterSpec(
        field="projectDataAtDeskGb",
        label="Project data at the desk",
        unit="GB",
        meaning="project files were copied to the device at the desk",
    ),
    HeroCounterSpec(
        field="workstationWattsAtDesk",
        label="Workstation watts at the desk",
        unit="W",
        meaning="the workstation's heat and noise are in the room with the user",
    ),
]

CHARTS = [
    ChartSpec(fields=["rackWatts"], unit="W", labels=["workstation power, in the rack"]),
    ChartSpec(fields=["projectDataInRackGb"], unit="GB", labels=["project data in the rack"]),
    ChartSpec(fields=["gpuLoadPercent"], unit="%", labels=["GPU load"]),
    ChartSpec(fields=["fanPercent"], unit="%", labels=["fan speed, in the rack"]),
    ChartSpec(fields=["pixelsDownMbps"], unit="Mb/s", labels=["pixels down the link"]),
    ChartSpec(fields=["inputUpKbps"], unit="kb/s", labels=["input up the link"]),
    ChartSpec(fields=["jobProgressPercent"], unit="%", labels=["GPU job progress"]),
]

VIZ = Viz(hero_counters=HERO_COUNTERS, charts=CHARTS, timeline=TimelineSpec())
