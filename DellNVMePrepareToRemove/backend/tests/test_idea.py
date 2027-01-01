"""Prepare to Remove's one idea: ask first, and nothing is on its way when the drive goes."""

from app.engine import ACT_PHASE, BUSY, SQUARE, WHAT_IF, Writes, finish, pull, request, simulate
from app.facts import WRITES


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_story_has_the_numbers_of_the_spec():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[900, 100, 0], [900, 0, 100], [1000, 0, 0], [1000, 0, 0], [900, 100, 0]]


def test_the_figures_add_to_1000_on_every_step():
    assert all(sum(r.value for r in s.ledger.rows) == WRITES for s in _act())


def test_after_a_request_that_was_answered_no_write_is_ever_lost():
    for waiting in range(0, WRITES + 1, 50):
        for w in (Writes(WRITES - waiting, waiting, 0), finish(Writes(WRITES - waiting, waiting, 0))):
            if request(w, helper=True):
                assert pull(w).lost == 0


def test_without_the_helper_the_request_is_never_answered():
    assert not request(BUSY, helper=False) and not request(finish(BUSY), helper=False)
    assert [r.value for r in _act()[-1].ledger.rows] == [r.value for r in _act()[0].ledger.rows]


def test_the_drive_with_the_operating_system_is_refused():
    assert not request(finish(BUSY), helper=True, holds_system=True)


def test_the_lamp_never_blinks_while_a_write_is_on_its_way():
    for s in _act():
        by = {k.region_id: k.text for k in s.looks}
        assert by["status-lamp"] != "blinks" or s.ledger.rows[1].value == 0
    assert all(c.ledger.rows[1].value == 0 for c in WHAT_IF.cells if "lamp blinks" in c.headline)


def test_the_squares_on_the_drive_are_the_writes():
    for s in _act():
        cells = {k.region_id: k.cells for k in s.looks}["fast-drive"]
        assert SQUARE * sum(c.count for c in cells if c.tone == "good") == s.ledger.rows[0].value
