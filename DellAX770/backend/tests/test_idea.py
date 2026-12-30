"""The AX-770's one idea: a server and a drive can go together if each server also mirrors itself."""

import pytest
from app.engine import ACT_PHASE, DIES, PIECE, TAKES, readable, simulate, state, usable
from app.facts import DRIVE_TB, DRIVES, NESTED, PLAIN, SERVERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _lost(label):
    return next(r.value for r in _act()[label].readouts if r.label == "data nobody can read")


def test_the_drives_bought_are_the_total_on_every_step():
    assert all(s.ledger.total == SERVERS * DRIVES * DRIVE_TB == 64 for s in _act().values())


def test_the_rows_of_the_story():
    assert _rows("Every piece is kept four times") == [56, 8, 0]
    assert _rows("One server is switched off") == [28, 4, 32]
    assert _rows("The missing copies are made again") == [28, 0, 36]


def test_the_same_ledger_and_two_different_evenings():
    four, two = "In that hour a drive dies", "The same hour with only two copies"
    assert _rows(four) == _rows(two) == [24.5, 3.5, 36]
    assert _lost(four) == "0 TB" and _lost(two) == "28 TB"


def test_no_two_copies_share_a_drive():
    for copies, holds in PIECE.items():
        assert len(set(holds)) == len(holds) == copies // SERVERS
    after = [i for i in PIECE[NESTED] if i != DIES] + [TAKES]
    assert len(set(after)) == 2 and DIES not in after


def test_the_drive_that_dies_holds_the_piece_in_both_stories():
    assert all(DIES in holds for holds in PIECE.values())


def test_what_each_form_survives():
    assert readable(NESTED, 1, 1) and not readable(PLAIN, 1, 1)
    assert not readable(NESTED, 1, 2)
    assert all(readable(c, 0, d) for c in (PLAIN, NESTED) for d in range(3))


def test_four_copies_hold_half_of_what_two_do():
    assert usable(NESTED) == 14 and usable(PLAIN) == 28


def test_four_copies_are_refused_for_any_other_number_of_servers():
    for n in (1, 3, 4, 16):
        with pytest.raises(ValueError):
            usable(NESTED, servers=n)


def test_nothing_is_lost_from_the_count():
    for off in (0, 1):
        for dead in range(3):
            for rebuilt in (False, True):
                rows = state(off, dead, rebuilt)
                assert min(rows) >= 0 and abs(sum(rows) - 64) < 1e-9
