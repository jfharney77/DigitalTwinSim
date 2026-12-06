"""What the shared chart components draw for DellPowerScaleF910.

Declarations only: every value the frontend draws is read from the trace by
the field names given here, and ``tests/test_viz.py`` holds them to the trace
on every step (``twinkit.viz``).

The ledger is the conservation identity drawn: the file data in /ifs on the
left, the two pools on the right, and the left total stated independently of
the two bands that leave it. The stacked chart is the same identity over time.
"""

from __future__ import annotations

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
)

_DATA = "File data in /ifs"
_F600 = "F600 pool"
_F910 = "F910 pool"

LEDGERS = [
    LedgerFlowSpec(
        id="where-the-data-sits",
        title="Where the file data sits",
        unit="TB",
        rows=[
            LedgerRowSpec(**{"from": _DATA, "to": _F600, "field": "usedF600Tb"}),
            LedgerRowSpec(**{"from": _DATA, "to": _F910, "field": "usedF910Tb"}),
        ],
        totals=[LedgerTotalSpec(node=_DATA, side="source", field="usedTb")],
        note=(
            "The two pools always sum to the data in the namespace: a policy "
            "move relocates data and neither adds nor loses any. Amounts are "
            "illustrative."
        ),
    ),
]

CHARTS = [
    ChartSpec(
        kind="stack",
        fields=["usedF600Tb", "usedF910Tb"],
        total="usedTb",
        unit="TB",
        title="File data by pool",
        labels=["on the F600 pool", "on the F910 pool"],
    ),
    ChartSpec(fields=["usableTb"], unit="TB", labels=["usable capacity"]),
    ChartSpec(fields=["usedPercent"], unit="%", labels=["cluster fullness"]),
    ChartSpec(fields=["pools"], unit="pools", labels=["node pools"]),
    ChartSpec(fields=["unprovisionedNodes"], unit="nodes", labels=["nodes in no pool"]),
    ChartSpec(fields=["namespaces"], unit="", labels=["namespaces"]),
]

HEROES = [
    HeroCounterSpec(
        field="namespaces",
        label="Namespaces",
        expected=1,
        meaning="More than one would mean the new pool arrived as a second file system.",
    ),
    HeroCounterSpec(
        field="pathsChanged",
        label="Paths changed",
        expected=0,
        meaning="Above zero would mean a directory was renamed or relocated to reach the new pool.",
    ),
]

VIZ = Viz(
    hero_counters=HEROES,
    ledgers=LEDGERS,
    charts=CHARTS,
    timeline=TimelineSpec(
        longest_reason="the SmartPools job is moving 90 TB between pools",
    ),
)
