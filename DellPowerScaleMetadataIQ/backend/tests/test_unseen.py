"""DCI-370: what the index cannot see, split by cluster.

The map draws a wedge per cluster from the ledger's change rate and the
state's index age. These tests pin that split to the engine's own fleet
counter on every step of every trace, and keep the fixture the frontend's
helper tests read equal to the engine.

Rewrite the fixture with ``WRITE_FIXTURES=1 pytest DellPowerScaleMetadataIQ``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.engine import CLUSTERS, LEDGER, baseline_minutes, simulate, unseen_by_cluster_k
from app.indexhost import SCENARIO_MODE, simulate_index_lost

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "unseen.json"

TRACES = {"main": simulate, **{k: (lambda m=m: simulate_index_lost(m)) for k, m in SCENARIO_MODE.items()}}


@pytest.mark.parametrize("name", list(TRACES))
def test_the_split_adds_up_to_the_fleet_counter_on_every_step(name):
    for s in TRACES[name]():
        split = unseen_by_cluster_k(s.index_age_minutes)
        assert sum(split.values()) == s.changes_not_in_index_k, (name, s.step)
        assert list(split) == [c.id for c in CLUSTERS]


def test_no_index_means_nothing_to_be_behind():
    assert unseen_by_cluster_k(None) == {"c1": 0, "c2": 0, "c3": 0}
    for s in simulate():
        if s.index_age_minutes is None:
            assert set(unseen_by_cluster_k(None).values()) == {0}


def test_the_split_on_the_steps_the_map_is_read_at():
    # Amsterdam 5, Austin 8, Singapore 2 thousand entries a minute.
    by_step = {s.step: (s.index_age_minutes, unseen_by_cluster_k(s.index_age_minutes)) for s in simulate()}
    assert by_step[4] == (310, {"c1": 1_550, "c2": 2_480, "c3": 620})
    assert by_step[5] == (332, {"c1": 1_660, "c2": 2_656, "c3": 664})
    assert by_step[6] == (4, {"c1": 20, "c2": 32, "c3": 8})
    assert by_step[7] == (26, {"c1": 130, "c2": 208, "c3": 52})
    assert by_step[8] == (27, {"c1": 135, "c2": 216, "c3": 54})
    assert by_step[9] == (28, {"c1": 140, "c2": 224, "c3": 56})
    assert by_step[10] == (4, {"c1": 20, "c2": 32, "c3": 8})


def test_the_largest_backlog_is_not_at_the_end_of_the_first_build():
    """The second snapshot is taken before its changes cross, so the index is
    oldest on the step after the first build, not on it."""
    totals = {s.step: s.changes_not_in_index_k for s in simulate()}
    assert max(totals, key=totals.get) == 5
    assert (totals[4], totals[5]) == (4_650, 4_980)


def test_the_quietest_cluster_sets_the_first_build_and_the_smallest_holds_most():
    minutes = {c.site: baseline_minutes(c) for c in CLUSTERS}
    assert minutes == {"Amsterdam": 140, "Austin": 87, "Singapore": 310}
    slowest = max(CLUSTERS, key=baseline_minutes)
    assert slowest.site == "Singapore"
    assert slowest.changes_per_minute_k == min(c.changes_per_minute_k for c in CLUSTERS)
    busiest = max(CLUSTERS, key=lambda c: c.changes_per_minute_k)
    assert busiest.site == "Austin"
    assert busiest.files_k + busiest.dirs_k == min(c.files_k + c.dirs_k for c in CLUSTERS)
    # More than half of the backlog at any age: 8 of 15 thousand a minute.
    split = unseen_by_cluster_k(28)
    assert split[busiest.id] * 2 > sum(split.values())


def test_the_wedge_fixture_is_the_engines_ledger_and_traces():
    fields = {"step", "phase", "index_age_minutes", "changes_not_in_index_k"}
    want = {
        "clusters": [
            led.model_dump(by_alias=True, include={
                "id", "name", "site", "namespace_region_id", "baseline_minutes", "changes_per_minute_k"})
            for led in LEDGER
        ],
        "traces": {
            name: [
                {**s.model_dump(by_alias=True, include=fields),
                 "unseenByClusterK": unseen_by_cluster_k(s.index_age_minutes)}
                for s in run()
            ]
            for name, run in TRACES.items()
        },
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
