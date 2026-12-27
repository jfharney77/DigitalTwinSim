"""What the shared chart components draw for DellPowerEdgeR360.

Declarations only: every value is read from the trace by field name
(``twinkit.viz``). The closet's temperature is drawn against the three class
ceilings at the site's altitude and against the build's own, so the reader
sees which line the afternoon crosses first and which one the build may
claim. The closet's constants are illustrative; the ceilings are Dell's."""

from __future__ import annotations

from twinkit.viz import ChartSpec, TimelineSpec, Viz

from .models import Build

CHARTS = [
    ChartSpec(
        fields=["closetC", "ceilingA2C", "ceilingA3C", "ceilingA4C", "buildCeilingC"],
        unit="°C",
        title="The closet against each class's ceiling (closet illustrative)",
        labels=["closet", "A2 ceiling", "A3 ceiling", "A4 ceiling", "this build's ceiling"],
    ),
    ChartSpec(fields=["headroomC"], unit="°C", labels=["headroom to the build's ceiling"]),
    ChartSpec(fields=["hoursSinceCoolingStopped"], unit="h", labels=["hours since cooling stopped"]),
]

TIMELINE = TimelineSpec(
    longest_reason=(
        "Dell's rules answering is the long step on the order form: every part is "
        "checked against the A3/A4 list, and every one that binds is named."
    ),
)


def viz_for(build: Build) -> Viz:
    """A refused build has a short trace with no afternoon; it declares the
    timeline and nothing to draw on it."""
    if build.refused:
        return Viz(timeline=TimelineSpec())
    return Viz(charts=CHARTS, timeline=TIMELINE)
