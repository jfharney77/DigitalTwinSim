"""What the shared chart components draw for DellPowerEdgeR660xs.

Declarations only: every value is read from the trace by field name
(``twinkit.viz``). The three class lines are drawn against altitude with the
build's own ceiling, so the reader sees the lines close; the hero line is
what the build's extended rating is worth at each altitude."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

from .models import Build

CHARTS = [
    ChartSpec(
        fields=["ceilingA2C", "ceilingA3C", "ceilingA4C", "buildCeilingC"],
        unit="°C",
        title="Each class's ceiling as the build climbs",
        labels=["A2 ceiling", "A3 ceiling", "A4 ceiling", "this build's ceiling"],
    ),
    ChartSpec(fields=["extendedRatingWorthC"], unit="°C", labels=["what the extended rating buys over A2"]),
    ChartSpec(fields=["altitudeM"], unit="m", labels=["altitude"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "The crossings are the long steps: two class lines meet, and the build's "
        "extended rating is checked against both."
    ),
)


def viz_for(build: Build) -> Viz:
    """A refused build has a one-step trace and nothing to draw."""
    if build.refused:
        return Viz(timeline=TimelineSpec())
    return Viz(charts=CHARTS, timeline=TIMELINE)
