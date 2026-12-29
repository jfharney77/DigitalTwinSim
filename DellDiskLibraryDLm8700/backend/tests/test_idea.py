"""The DLm8700's one idea: a tape that has been thrown away keeps its room on the disk."""

import inspect

from app import engine
from app.engine import ACT_PHASE, START_TB, drives_seen, scratch, simulate, write
from app.facts import ENGINES, LIBRARY_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_library_is_500_tb_on_every_step():
    assert all(s.ledger.total == LIBRARY_TB == 500 for s in _act().values())


def test_the_steps_read_as_dells_rule_says():
    assert [_rows(label) for label in _act()] == [[300, 0, 200], [180, 120, 200], [280, 120, 100], [360, 45, 95], [360, 0, 140]]


def test_throwing_tapes_away_frees_exactly_nothing():
    assert _rows("A month of tapes")[2] == _rows("Thrown away, and still there")[2]
    for tb in range(0, 301, 10):
        assert sum(scratch(300, 0, tb)) == 300


def test_erasing_takes_scratched_tapes_and_never_one_in_use():
    for new in range(0, 321):
        current, scratched, refused = write(180, 120, new)
        assert current == 180 + new - refused and 0 <= scratched <= 120


def test_nothing_is_erased_before_85_percent():
    assert START_TB == 425
    assert write(180, 120, 124)[1] == 120 and write(180, 120, 125)[1] == 95


def test_no_tape_drive_is_ever_installed():
    assert drives_seen() == ENGINES * 512 == 3_072
    for s in _act().values():
        assert next(k for k in s.looks if k.region_id == "real-drives").text == "0"


def test_the_squares_show_the_ledger():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "folder").cells
        assert sum(c.count for c in cells) == 100
        assert [c.count * 5 for c in cells] == [r.value for r in s.ledger.rows if r.value]


def test_a_library_that_never_erases_can_fill_up():
    assert write(240, 60, 250, 2 * LIBRARY_TB) == (440, 60, 50)
    assert "never" in inspect.getsource(engine._answer)
