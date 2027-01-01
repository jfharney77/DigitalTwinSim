"""Write Protect Mode's one idea: the last write stops everybody, and what is deleted isn't free yet."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, alerts, collect, delete, may_write, simulate, store
from app.facts import ADVISED, CAPACITY, NEEDED_TO_LEAVE, SERVERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(label, block):
    return next(k for k in _act()[label].looks if k.region_id == block)


def test_the_three_figures_add_to_the_whole_appliance():
    assert all(s.ledger.total == CAPACITY == 100 for s in _act().values())
    assert [_rows(label) for label in _act()] == [[85, 0, 15], [99, 0, 1], [100, 0, 0], [95, 5, 0], [95, 0, 5], [85, 0, 15]]


def test_at_no_free_space_no_volume_takes_a_write():
    for label in ("The last space is gone", "An old volume is deleted, and nothing opens"):
        doors = _look(label, "write-doors")
        assert [(c.tone, c.count) for c in doors.cells] == [("warn", SERVERS)]
        assert _look(label, "others").text == "24 refused"


def test_reading_works_at_every_level():
    assert all(next(k for k in s.looks if k.region_id == "read-door").tone == "good" for s in _act().values())


def test_deleting_frees_nothing_until_it_is_collected():
    full = store(ADVISED, 99)
    gone = delete(full, 5)
    assert gone[2] == full[2] == 0 and not may_write(gone[2], True)
    assert may_write(collect(gone)[2], True)


@pytest.mark.parametrize("gigabytes, opens", [(10, False), (16, True), (20, True)])
def test_writing_begins_again_at_16_gigabytes(gigabytes, opens):
    free = collect(delete(store(ADVISED, 15), gigabytes / 1000))[2]
    assert may_write(round(free, 6), True) is opens
    assert NEEDED_TO_LEAVE * 1000 == 16


def test_the_alerts_change_nothing_by_themselves():
    assert alerts(store(69, 0)) == 0 and alerts(store(85, 0)) == 2 and alerts(store(99, 0)) == 8
    assert may_write(store(99, 0)[2], False)


def test_the_panel_says_still_nobody_right_after_deleting():
    start, wanted, act = (next(k for k in WHAT_IF.knobs if k.id == i) for i in ("start", "wanted", "act"))
    key = f"{start.options.index('85 TB')}-{wanted.options.index('15 TB')}-{act.options.index('5 TB, a moment ago')}"
    assert next(c for c in WHAT_IF.cells if c.key == key).headline.startswith("Still nobody can write")
