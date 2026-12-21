"""Losing the index host (DCI-245): the arithmetic, the traces, the routes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.indexhost as ih
from app.anatomy import ANATOMY
from app.engine import (
    entries_on_clusters_k,
    fleet_baseline_minutes,
    fleet_changes_per_minute_k,
    simulate,
    tree_walk_dirs_k,
)
from app.main import app
from app.sizing import DEFAULT_BYTES_PER_DOCUMENT, DEFAULT_DOCUMENTS, primary_bytes
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
USED = primary_bytes(DEFAULT_DOCUMENTS, DEFAULT_BYTES_PER_DOCUMENT)


def test_pure_and_deterministic():
    assert_engine_is_pure(ih, also_ban=["random"])
    for mode in ih.MODES:
        assert ih.simulate_index_lost(mode) == ih.simulate_index_lost(mode)


def test_a_replica_needs_a_second_node():
    assert ih.replicas_allocated(1, 1) == 0
    assert ih.replicas_allocated(2, 1) == 1
    assert ih.replicas_allocated(2, 0) == 0


def test_recovery_minutes():
    assert ih.recovery_minutes("rebuild", USED) == fleet_baseline_minutes()
    assert ih.recovery_minutes("restore", USED) == 27
    assert ih.recovery_minutes("replica", USED) == 0
    with pytest.raises(ValueError):
        ih.recovery_minutes("hope", USED)


def test_table_is_ordered_low_to_high():
    rows = {r.id: r for r in ih.host_risk().rows}
    assert all(r.low <= r.used <= r.high for r in rows.values())
    assert (rows["restore"].low, rows["restore"].high) == (11, 81)
    assert rows["primary"].used == USED


@pytest.mark.parametrize("mode", ih.MODES)
def test_the_walk_returns_exactly_while_the_index_is_empty(mode):
    trace = ih.simulate_index_lost(mode)
    regions = {r.id for r in ANATOMY.regions}
    walk = tree_walk_dirs_k() * 1000
    assert [s.step for s in trace] == list(range(len(trace)))
    assert len({s.phase for s in trace}) == len(trace)
    times = [s.elapsed_minutes for s in trace]
    assert times == sorted(set(times))
    for s in trace:
        assert set(s.active_regions) <= regions
        empty = s.docs_in_index_k == 0
        assert s.directories_walked_by_query == (walk if empty else 0)
        assert s.directories_walked_by_query + s.tree_walk_avoided_dirs_k * 1000 == walk
        assert empty == (s.index_copies == 0) == (s.index_age_minutes is None)
        if not empty:
            snap = s.elapsed_minutes - s.index_age_minutes
            assert s.docs_in_index_k == entries_on_clusters_k(snap)
            assert s.changes_not_in_index_k == (
                fleet_changes_per_minute_k() * s.index_age_minutes
            )
    assert any(s.docs_in_index_k == 0 for s in trace) == (mode != "replica")
    assert trace[-1].directories_walked_by_query == 0


@pytest.mark.parametrize("mode", ["rebuild", "restore"])
def test_the_gap_lasts_recovery_minutes(mode):
    at = {s.phase: s for s in ih.simulate_index_lost(mode)}
    gap = at["back"].elapsed_minutes - at["recover"].elapsed_minutes
    assert gap == ih.recovery_minutes(mode, USED)
    assert at["back"].cluster_full_passes == (6 if mode == "rebuild" else 3)


def test_the_failure_starts_where_the_main_trace_ends():
    last = simulate()[-1]
    for mode in ih.MODES:
        first = ih.simulate_index_lost(mode)[0]
        for field in ("elapsed_minutes", "docs_in_index_k", "index_age_minutes",
                      "batches_sent", "changes_not_in_index_k"):
            assert getattr(first, field) == getattr(last, field), field


def test_routes():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    # The last id is app/cadence.py's burst (DCI-328); it has its own tests.
    assert ids[:-1] == [ih.DEFAULT_ID, *ih.SCENARIO_MODE]
    plain = client.get("/api/index").json()
    assert client.get(f"/api/index?scenario={ih.DEFAULT_ID}").json() == plain
    assert "scenario" not in plain
    for sid in ih.SCENARIO_MODE:
        novice = client.get(f"/api/index?scenario={sid}&level=1").json()
        expert = client.get(f"/api/index?scenario={sid}&level=5").json()
        assert novice["scenario"]["id"] == sid
        for a, b in zip(novice["trace"], expert["trace"]):
            assert len(a["description"]) > len(b["description"])
    assert client.get("/api/index?scenario=nope").status_code == 404
