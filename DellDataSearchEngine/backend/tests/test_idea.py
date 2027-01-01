"""The one idea: notes in memory find the candidates, and a few originals from disk put them right."""

from app.engine import ACT_PHASE, BY_NOTES, gigabytes, opened, right, second_look, simulate
from app.facts import ANSWERS, NOTE_BYTES, ORIGINAL_BYTES, PASSAGES, SECOND_LOOK


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_rows_are_the_story():
    rows = [[r.value for r in s.ledger.rows] for s in _act().values()]
    assert rows == [[0, 100_000_000, 0], [0, 5000, 99_995_000], [5000, 0, 99_995_000], [4970, 30, 99_995_000], [4700, 300, 99_995_000]]
    assert all(sum(r) == PASSAGES for r in rows)


def test_a_note_is_29_times_shorter():
    assert (ORIGINAL_BYTES, NOTE_BYTES) == (4096, 142) and round(ORIGINAL_BYTES / NOTE_BYTES) == 29


def test_memory_follows_the_passages_and_never_the_question():
    assert (gigabytes(PASSAGES, False), gigabytes(PASSAGES, True)) == (409.6, 14.2)
    act = _act()
    seen = {k.text for label in ("Look at the notes only", "Open thirty originals", "A hundred answers, please") for k in act[label].looks if k.region_id == "memory"}
    assert seen == {"14.2 of 256 GB"}


def test_three_originals_are_opened_for_each_answer():
    assert all(opened(n) == SECOND_LOOK * n for n in (1, 10, 100))


def test_what_the_notes_missed_does_not_come_back():
    assert len(set(BY_NOTES)) == opened(ANSWERS) and 8 not in BY_NOTES
    found = second_look(BY_NOTES, ANSWERS)
    assert 8 not in found and set(found) <= set(BY_NOTES) and found == sorted(found)
    assert right(BY_NOTES[:ANSWERS]) == 7 and right(found) == 9
