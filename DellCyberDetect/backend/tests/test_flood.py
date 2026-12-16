"""The snapshot-flood scenario: a count of copies spent by new copies."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY, TOTAL_SNAPSHOTS
from app.leveling import registry
from app.main import app
from app.scenario_flood import (
    FLOOD_INFO,
    FLOOD_TOTAL_MINUTES,
    SCHEDULE_MINUTES,
    SNAPSHOT_FLOOD,
    simulate_snapshot_flood,
)
from app.scenarios import VAULT_SOURCE, simulate_scenario
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(
    phases=["clean", "adminuse", "encrypt", "flood", "inspect", "classify",
            "verdict", "recover", "restored"],
    anatomy=ANATOMY,
)
BRANCHES = pytest.mark.parametrize("locked", [False, True])


def _retained(s) -> int:
    return s.snapshots_taken - s.snapshots_expired


@BRANCHES
def test_trace_invariants(locked):
    assert_trace_invariants(simulate_snapshot_flood(locked), PROFILE)
    assert_deterministic(lambda: simulate_snapshot_flood(locked))


def test_module_is_pure():
    import app.scenario_flood as module

    assert_engine_is_pure(module)


def test_the_scenario_is_the_unlocked_branch():
    assert simulate_scenario(SNAPSHOT_FLOOD) == simulate_snapshot_flood(False)


def test_after_the_flood_all_seven_retained_copies_are_corrupt():
    trace = simulate_snapshot_flood()
    last_flood = [s for s in trace if s.phase == "flood"][-1]
    assert _retained(last_flood) == TOTAL_SNAPSHOTS
    assert last_flood.snapshots_corrupted == TOTAL_SNAPSHOTS
    # Every eviction was made by a new copy, one for one.
    for s in trace:
        if s.phase == "flood":
            new = s.snapshots_taken - TOTAL_SNAPSHOTS
            assert s.snapshots_expired == s.snapshots_corrupted == new


def test_the_verdict_reports_none_and_never_names_a_copy():
    trace = simulate_snapshot_flood()
    assert all(s.last_clean_snapshot == -1 for s in trace)
    verdict = next(s for s in trace if s.phase == "verdict")
    assert verdict.verdict == "no-clean-copy-on-array"
    recover = next(s for s in trace if s.phase == "recover")
    assert recover.recovery_source == VAULT_SOURCE


def test_with_the_lock_the_last_clean_copy_is_kept_and_named():
    trace = simulate_snapshot_flood(True)
    for s in trace:
        if s.phase != "restored":
            assert s.snapshots_expired == 0, "a locked copy was evicted"
            assert _retained(s) - s.snapshots_corrupted == TOTAL_SNAPSHOTS
    verdict = next(s for s in trace if s.phase == "verdict")
    assert verdict.verdict == "clean-copy-named"
    first_corrupt = _retained(verdict) - verdict.snapshots_corrupted + 1
    assert verdict.last_clean_snapshot == first_corrupt - 1 == TOTAL_SNAPSHOTS
    recover = next(s for s in trace if s.phase == "recover")
    assert recover.recovery_source == "array-snapshot"
    unlocked = next(s for s in simulate_snapshot_flood() if s.phase == "recover")
    assert recover.recovery_point_age_hours < unlocked.recovery_point_age_hours


@BRANCHES
def test_total_loss_takes_less_than_one_schedule_interval(locked):
    trace = simulate_snapshot_flood(locked)
    before = next(s for s in trace if s.phase == "encrypt")
    full = [s for s in trace if s.phase == "flood"][-1]
    assert before.snapshots_corrupted == 0
    assert FLOOD_TOTAL_MINUTES < SCHEDULE_MINUTES
    assert (full.elapsed_hours - before.elapsed_hours) * 60 < SCHEDULE_MINUTES
    assert full.snapshots_corrupted * full.snapshot_interval_minutes == FLOOD_TOTAL_MINUTES


@BRANCHES
def test_alerts_stay_at_zero_and_confidence_comes_from_content(locked):
    trace = simulate_snapshot_flood(locked)
    assert all(s.metadata_alerts == 0 for s in trace)
    scored = next(i for i, s in enumerate(trace) if s.phase == "classify")
    assert all(s.content_confidence_percent == 0 for s in trace[:scored])
    top = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == top] == ["inspect"]


def test_the_prose_is_leveled_and_is_not_presented_as_powerstore():
    for locked in (False, True):
        for s in simulate_snapshot_flood(locked):
            assert registry().get(s.description), s.label
    assert "PowerStore snapshots expire by date" in FLOOD_INFO.intro


def test_the_endpoint_serves_both_branches_and_leaves_others_alone():
    client = TestClient(app)
    path = f"/api/detect?scenario={SNAPSHOT_FLOOD}"
    plain = client.get(path).json()
    held = client.get(f"{path}&locked=true").json()
    assert plain["locked"] is False and held["locked"] is True
    assert "lockedCopies" not in plain["trace"][0]
    assert held["trace"][0]["lockedCopies"] == TOTAL_SNAPSHOTS
    for other in ("baseline", "dwell-exceeds-retention"):
        a = client.get(f"/api/detect?scenario={other}").json()
        assert a == client.get(f"/api/detect?scenario={other}&locked=true").json()
        assert "locked" not in a
        assert "snapshotIntervalMinutes" not in a["trace"][0]
