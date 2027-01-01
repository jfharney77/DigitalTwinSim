"""Keep Your Hard Drive's one idea: the drive that can't be wiped is the one that has to be handed over whole."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, fates, may_buy, simulate
from app.facts import ANSWERING, FAILED


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(label, region):
    return next(k for k in _act()[label].looks if k.region_id == region)


def test_every_step_accounts_for_all_forty():
    assert [_rows(label) for label in _act()] == [[14, 0, 26], [0, 40, 0], [40, 0, 0], [20, 17, 3], [0, 38, 2]]
    assert all(s.ledger.total == FAILED == 40 for s in _act().values())


def test_a_silent_drive_is_never_counted_as_wiped():
    for answering in range(FAILED + 1):
        unreadable, kept, gone = fates(0, 0, answering)
        assert unreadable == answering and gone == FAILED - answering and kept == 0
    with pytest.raises(AssertionError):
        fates(0, FAILED, 1)
    assert ANSWERING + 26 == FAILED


def test_the_service_cannot_be_added_after_the_first_failure():
    assert may_buy(0) and not any(may_buy(n) for n in range(1, 5))
    assert _rows("Half and half, and one server too late")[2] == 3


def test_a_kept_drive_is_not_a_destroyed_one():
    for label in ("With the service, bought with the servers", "A year later, somebody counts the cupboard"):
        assert _look(label, "shredder").text == "0 done"


def test_the_colours_of_the_drives_are_the_ledger():
    tones = ("good", "second", "warn")
    for label in _act():
        cells = {c.tone: c.count for c in _look(label, "drives").cells}
        assert [cells.get(t, 0) for t in tones] == _rows(label)


def test_only_full_encryption_or_full_cover_empties_the_last_row_whatever_the_drives_do():
    silent = {c.key: c.ledger.rows[2].value for c in WHAT_IF.cells if c.key.endswith("-0")}
    assert {k for k, v in silent.items() if v == 0} == {"0-2-0", "1-2-0", "2-0-0", "2-1-0", "2-2-0"}
