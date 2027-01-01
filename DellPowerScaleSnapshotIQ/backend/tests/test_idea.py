"""SnapshotIQ's one idea: what is deleted stays until the last snapshot that holds it is gone."""

from app.engine import ACT_PHASE, WHAT_IF, alive, free_from, held, holds, simulate
from app.facts import CLUSTER_TB, DELETED_TB, KEEP_DAYS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_cluster_is_the_total_on_every_step():
    assert all(s.ledger.total == CLUSTER_TB == 200 for s in _act())


def test_the_story_in_numbers():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[180, 0, 20], [140, 40, 20], [150, 40, 10], [150, 40, 10], [150, 0, 50]]


def test_there_are_seven_snapshots_every_day():
    assert all(len(alive(d)) == KEEP_DAYS == 7 for d in range(20))


def test_one_snapshot_from_before_is_enough_to_hold_everything():
    everything = set(alive(0))
    for keep in everything:
        assert held(0, everything - {keep}) == DELETED_TB
    assert held(0, everything) == 0


def test_deleting_the_newest_frees_nothing_and_only_moves_the_day():
    newest = alive(1)[-3:]
    assert held(1, newest) == DELETED_TB
    assert free_from() == 7 and free_from(newest) == 5
    assert sum(map(holds, newest)) == 2


def test_deleting_the_oldest_alone_does_not_move_the_day():
    assert free_from(alive(0)[:3]) == free_from()


def test_with_a_disk_missing_nothing_gets_free_even_when_the_time_is_up():
    assert all(held(d, (), healthy=False) == DELETED_TB for d in range(20))
    broken = [c for c in WHAT_IF.cells if c.key.endswith("-1")]
    assert broken and all(c.ledger.rows[1].value == DELETED_TB for c in broken)
