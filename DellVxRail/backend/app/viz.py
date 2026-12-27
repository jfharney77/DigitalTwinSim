"""What the shared chart components draw for DellVxRail.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds the declaration
to the trace on every step (``twinkit.viz``).

The first-run trace carries two per-step series and no ledger that sums, so
only charts and the timeline are declared."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    TimelineSpec,
    Viz,
)

CHARTS = [
    ChartSpec(fields=["powerWatts"], unit="W", labels=["cluster power"]),
    ChartSpec(fields=["progressPercent"], unit="%", labels=["first-run progress"]),
    ChartSpec(fields=["elapsedSeconds"], unit="s", labels=["time since AC power"]),
]

VIZ = Viz(charts=CHARTS, timeline=TimelineSpec())

# The two-node scenarios (app/twonode.py) draw their own series: the vote
# against the majority it needs, and what that decides.
TWO_NODE_VIZ = Viz(
    charts=[
        ChartSpec(
            fields=["votesReachable", "votesNeeded"],
            unit="votes",
            labels=["votes reachable", "votes needed"],
        ),
        ChartSpec(fields=["vmsRunning"], unit="VMs", labels=["virtual machines running"]),
        ChartSpec(fields=["dataCopiesHealthy"], unit="copies", labels=["current data copies"]),
    ],
    timeline=TimelineSpec(),
)
