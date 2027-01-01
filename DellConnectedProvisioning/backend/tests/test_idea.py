"""The one idea: all but the personal part is loaded before the box is closed, and that keeps for six months."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, minutes, simulate, split
from app.facts import LIMIT_MONTHS, LINE_MBITS, PERSONAL_GB, PROGRAMS_GB, TOTAL_GB


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(s):
    return [r.value for r in s.ledger.rows]


def test_seventeen_gigabytes_on_every_step():
    assert [_rows(s) for s in _act()] == [[0, 0, 17], [10, 0, 7], [16.5, 0, 0.5], [16.5, 0.5, 0], [16.5, 0, 0.5], [10, 7, 0]]
    assert all(s.ledger.total == TOTAL_GB == 17 for s in _act())


def test_the_squares_agree_with_the_ledger():
    for s in _act():
        cells = {c.tone: c.count for k in s.looks if k.region_id == "drive" for c in k.cells}
        factory, home, missing = _rows(s)
        assert cells.get("on", 0) + cells.get("warn", 0) == 2 * factory and cells.get("second", 0) == 2 * home and cells.get("off", 0) == 2 * missing


def test_minutes_are_the_gigabytes_at_home_divided_by_the_line():
    for s in _act():
        assert s.readouts[1].value == f"{_rows(s)[1] * 8000 / LINE_MBITS / 60:.1f}"
    assert (round(minutes(PERSONAL_GB), 1), round(minutes(PROGRAMS_GB), 1)) == (1.3, 18.7)


def test_within_six_months_the_common_programs_are_never_loaded_again():
    for months in (0, 0.25, 3, LIMIT_MONTHS):
        assert split(True, months)[1] == PERSONAL_GB
    assert split(True, LIMIT_MONTHS + 1) == split(False, 0)


def test_a_sealed_laptop_gains_nothing_on_the_shelf():
    sealed, waiting = _act()[2], _act()[4]
    assert _rows(sealed) == _rows(waiting)


def test_without_the_service_the_shelf_does_not_matter():
    assert {split(False, m) for m in (0, 6, 7, 24)} == {(10, 7)}


def test_the_school_and_the_five_hundred():
    assert 500 * PROGRAMS_GB / 1000 == 3.5 and 300 * PROGRAMS_GB / 1000 == pytest.approx(2.1)
    assert 97 == round(100 * split(True, 0)[0] / TOTAL_GB)


def test_every_answer_of_the_panel_is_a_whole_laptop():
    assert all(c.ledger.total == TOTAL_GB and c.ledger.rows[2].value == 0 for c in WHAT_IF.cells)
