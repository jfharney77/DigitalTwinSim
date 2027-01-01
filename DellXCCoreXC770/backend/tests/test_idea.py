"""The XC770's one idea: the machine moves at once, and its data only as far as it is asked for."""

from app.engine import ACT_PHASE, BEFORE, at_home, fetched, shelves, simulate
from app.facts import DATA_GB, SERVERS, TOUCHED_DAY, TOUCHED_MONTH


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_thousand_gigabytes_are_all_there_on_every_step():
    assert all(s.ledger.total == DATA_GB == 1000 for s in _act())
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[1000, 0], [333, 667], [466, 534], [700, 300], [333, 667]]


def test_without_a_read_nothing_moves():
    for n in range(3, 17):
        assert fetched(n, 0) == 0 and at_home(n, 0) == DATA_GB // (n - 1)


def test_what_was_touched_is_always_at_home_and_all_of_it_only_when_all_was_opened():
    for n in range(3, 17):
        for touched in range(0, DATA_GB + 1, 50):
            assert at_home(n, touched) >= touched
            assert (at_home(n, touched) == DATA_GB) == (touched == DATA_GB)


def test_two_thirds_of_a_day_and_of_a_month_come_over_the_network():
    assert fetched(SERVERS, TOUCHED_DAY) == 133 and fetched(SERVERS, TOUCHED_MONTH) == 367


def test_there_are_two_copies_of_everything_before_and_after_settling_in():
    assert sum(BEFORE.values()) == 2 * DATA_GB
    for touched in (0, TOUCHED_DAY, TOUCHED_MONTH):
        assert sum(shelves(at_home(SERVERS, touched)).values()) == 2 * DATA_GB


def test_a_dead_server_leaves_a_whole_set_on_the_others():
    left = shelves(at_home(SERVERS, TOUCHED_MONTH))
    assert left["a"] + left["c"] + left["d"] >= DATA_GB and left["c"] == 333
