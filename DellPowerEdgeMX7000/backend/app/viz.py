"""What the shared chart components draw for DellPowerEdgeMX7000.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds them to the
trace on every step (``twinkit.viz``)."""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    TimelineSpec,
    Viz,
)

CHARTS = [
    ChartSpec(fields=["sledsRunning"], unit="sleds", labels=["sleds running"]),
    ChartSpec(fields=["fabricLogins"], unit="logins", labels=["fabric logins"]),
    ChartSpec(fields=["handsOnActions"], unit="actions", labels=["hands-on actions"]),
    ChartSpec(fields=["identitiesReserved"], unit="", labels=["identities reserved"]),
    ChartSpec(fields=["identitiesChanged"], unit="", labels=["identities changed"]),
    ChartSpec(fields=["settingsReEntered"], unit="", labels=["settings re-entered"]),
    ChartSpec(fields=["neighboursDisturbed"], unit="", labels=["neighbours disturbed"]),
]

VIZ = Viz(ledgers=[], charts=CHARTS, timeline=TimelineSpec())

#: The test-by-swapping scenario: the old counter beside the two new ones.
SWAP_CHARTS = [
    ChartSpec(fields=["workloadsRunning"], unit="workloads", labels=["workloads running"]),
    ChartSpec(fields=["sledsWearingAnotherIdentity"], unit="sleds",
              labels=["sleds wearing another identity"]),
    ChartSpec(fields=["identitiesChanged"], unit="", labels=["identities changed"]),
    ChartSpec(fields=["neighboursDisturbed"], unit="", labels=["neighbours disturbed"]),
    ChartSpec(fields=["handsOnActions"], unit="actions", labels=["hands-on actions"]),
]

SWAP_VIZ = Viz(ledgers=[], charts=SWAP_CHARTS, timeline=TimelineSpec())
