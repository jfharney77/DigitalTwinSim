"""The VEP 1400's one idea: a new job comes down the line, and all jobs share the same cores."""

from itertools import product

from app.engine import ACT_PHASE, free, share, simulate
from app.facts import ATTACK, CORES, QUIET, SIZES


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_sixteen_cores_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [
        [0, 0, 0, 16], [4, 0, 0, 12], [4, 6, 0, 6], [4, 6, 4, 2], [3, 10, 3, 0], [4, 6, 4, 2]]
    assert all(s.ledger.total == CORES for s in _act())


def test_nobody_gets_more_than_was_asked_or_than_there_is():
    for cores, wish, fixed in product(SIZES, range(0, 20), (False, True)):
        wants = (4, wish, 4)
        got = share(cores, wants, fixed)
        assert all(0 <= g <= w for g, w in zip(got, wants)) and free(cores, got) >= 0


def test_shared_by_need_nothing_is_free_while_someone_waits():
    for cores, wish in product(SIZES, range(0, 20)):
        got = share(cores, (4, wish, 4), False)
        if 8 + wish > cores:
            assert free(cores, got) == 0


def test_fixed_shares_never_lose_a_core_to_a_neighbour():
    quiet = share(CORES, QUIET, True)
    for wish in range(6, 20):
        got = share(CORES, (4, wish, 4), True)
        assert got == quiet == QUIET


def test_the_others_suffer_from_the_firewalls_ninth_core_on():
    assert share(CORES, (4, 8, 4), False) == (4, 8, 4)
    assert share(CORES, (4, 9, 4), False)[0] < 4
    assert sum((4, ATTACK, 4)) - CORES == 2


def test_one_trip_however_many_programs():
    assert {_look(s, "trips").text for s in _act()} == {"1 trip"}


def test_the_seats_on_the_map_are_the_ledger():
    for s in _act():
        cells = {c.tone: c.count for c in _look(s, "cores").cells}
        assert [cells.get(t, 0) for t in ("second", "on", "good")] == [r.value for r in s.ledger.rows[:3]]
