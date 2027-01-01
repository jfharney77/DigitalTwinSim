"""The mark's one idea: the job stops at it, and what it leaves lying is still where it was."""

from app.engine import ACT_PHASE, Store, delete, rooms, run_job, simulate, write_directly
from app.facts import ARCHIVE, NEW, OLD, SQUARE


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows():
    return [[r.value for r in s.ledger.rows] for s in _act()]


def test_the_archive_is_500_tb_on_every_step():
    assert all(sum(r) == ARCHIVE == 500 for r in _rows())


def test_the_numbers_of_the_story():
    assert _rows() == [[400, 50, 50], [450, 0, 50], [450, 0, 50], [490, 0, 10], [450, 0, 50]]
    assert [s.readouts[0].value for s in _act()] == ["80 TB", "30 TB", "30 TB", "30 TB", "none"]


def test_every_square_of_both_groups_is_drawn():
    for s in _act():
        looks = {k.region_id: k for k in s.looks}
        assert sum(c.count for c in looks["archive"].cells) == ARCHIVE // SQUARE
        assert sum(c.count for c in looks["fast"].cells) == (NEW + OLD) // SQUARE


def test_the_job_never_fills_past_the_mark_and_loses_nothing():
    for filled in range(0, ARCHIVE + 1, 10):
        for old in range(0, 200, 10):
            s = run_job(Store(filled, old))
            assert s.filled <= max(filled, 450) and s.spilled == 0
            assert s.filled + s.old == filled + old
            assert run_job(s) == s, "a second night changes nothing"


def test_direct_writing_goes_past_the_mark_and_only_stops_when_full():
    assert write_directly(Store(450, 30), 40).filled == 490
    full = write_directly(Store(450, 30), 80)
    assert full.filled == ARCHIVE and full.spilled == 30


def test_without_the_mark_nothing_stays_behind_and_a_full_archive_spills():
    assert run_job(Store(400, 80), None) == Store(480, 0), "all of it would have fitted this time"
    s = run_job(Store(460, 80), None)
    assert s.old == 0 and s.filled == ARCHIVE and s.spilled == 40


def test_what_went_past_the_mark_has_to_go_first():
    assert rooms(delete(Store(490, 30, 40), 40)) == (450, 0, 50)
    assert rooms(delete(Store(490, 30, 40), 70)) == (420, 30, 50)
