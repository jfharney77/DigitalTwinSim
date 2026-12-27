"""The default trace, pinned.

The one-node counterfactual is served from the same endpoint, and a scenario
must never change the trace a reader gets with no scenario named. The numbers
are pinned here; the prose is free to be edited."""

from __future__ import annotations

from app.engine import simulate

PINNED = [
    # phase, cluster nodes, pools, unprovisioned, usable TB, F600 TB, F910 TB, used %
    ("running", 4, 1, 0, 184.32, 150, 0, 81.4),
    ("rack", 4, 1, 0, 184.32, 150, 0, 81.4),
    ("join", 7, 1, 3, 184.32, 150, 0, 81.4),
    ("pool", 7, 2, 0, 921.6, 150, 0, 16.3),
    ("policy", 7, 2, 0, 921.6, 150, 0, 16.3),
    ("move", 7, 2, 0, 921.6, 110, 40, 16.3),
    ("tiered", 7, 2, 0, 921.6, 60, 90, 16.3),
]


def test_the_default_trace_is_pinned():
    got = [
        (s.phase, s.cluster_nodes, s.pools, s.unprovisioned_nodes, s.usable_tb,
         s.used_f600_tb, s.used_f910_tb, s.used_percent)
        for s in simulate()
    ]
    assert got == PINNED
