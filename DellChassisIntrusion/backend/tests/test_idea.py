"""The switch's one idea: with the plug out it lives on a coin cell, and the log doesn't look any different without it."""

from app.engine import ACT_PHASE, NEVER, cell_alive, count, every, noted, simulate
from app.facts import CELL_YEARS, HALVES, PLUG_OUT


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows():
    return [[r.value for r in s.ledger.rows] for s in _act()]


def test_twenty_openings_on_every_step_and_a_square_for_each():
    assert all(sum(r) == HALVES == 20 for r in _rows())
    for s in _act():
        cells = next(k for k in s.looks if k.region_id == "log").cells
        assert sum(c.count for c in cells) == HALVES


def test_the_numbers_of_the_story():
    assert _rows() == [[14, 6, 0], [0, 0, 20], [14, 0, 6], [14, 5, 1], [14, 6, 0]]


def test_the_cell_never_changes_the_first_figure():
    assert {count(p, life)[0] for p in (NEVER, (6,), every(4), every(3)) for life in range(0, 12)} == {14}


def test_with_a_good_cell_nothing_goes_unnoted():
    assert all(noted(h, NEVER, 10) for h in range(HALVES))


def test_only_openings_without_the_plug_can_be_lost():
    lost = {h for h in range(HALVES) if not noted(h, NEVER, CELL_YEARS)}
    assert lost == set(PLUG_OUT) == {h for h in PLUG_OUT if not cell_alive(h, NEVER, CELL_YEARS)}


def test_a_schedule_no_longer_than_the_cells_life_loses_nothing():
    for life in range(1, 11):
        for gap in range(1, life + 1):
            assert count(every(gap), life)[2] == 0


def test_no_step_and_no_square_says_who_it_was():
    assert all(next(k.text for k in s.looks if k.region_id == "who") == "unknown" for s in _act())
