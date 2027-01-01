"""Retention Lock's one idea: nobody can shorten it, so a mistake is kept as faithfully as a backup."""

import pytest

from app.engine import (ACT_PHASE, BEFORE, FULL, LOCKED, SLIPPED, TYPED_WEEKS, Pile, allowed, could_free, count, move_date, simulate)
from app.facts import LONGEST_YEARS, STORE_TB, WEEKS_PER_YEAR


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_store_is_the_total_on_every_step():
    assert all(s.ledger.total == STORE_TB == 100 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert [count(p) for p in (BEFORE, LOCKED, SLIPPED, FULL)] == [(0, 40, 60), (40, 0, 60), (90, 0, 10), (98, 2, 0)]
    assert [could_free(p) for p in (BEFORE, LOCKED, SLIPPED, FULL)] == [40, 0, 0, 2]


def test_the_ledger_keeps_the_slip_apart():
    assert _rows("Seven years, and seven weeks were meant") == [40, 50, 0, 10]
    assert _rows("The store is full") == _rows("The next slip is refused") == [48, 50, 2, 0]


def test_the_thief_changes_nothing():
    assert _rows("A thief has the password") == _rows("Locked for a year")


def test_only_time_makes_the_locked_part_smaller():
    assert count(FULL, week=0)[0] == 98
    assert count(FULL, week=WEEKS_PER_YEAR)[0] == 50
    assert count(FULL, week=TYPED_WEEKS)[0] == 0


@pytest.mark.parametrize("weeks", [0.1, 1, 7, 51, 53, 400])
def test_a_date_moves_only_later(weeks):
    longest = 10 * WEEKS_PER_YEAR
    moved = move_date(Pile(1, WEEKS_PER_YEAR), weeks, longest)
    assert moved.weeks == max(weeks, WEEKS_PER_YEAR)


def test_no_lock_is_shorter_than_12_hours_or_longer_than_70_years():
    forever = 1000 * WEEKS_PER_YEAR
    assert allowed(LONGEST_YEARS * WEEKS_PER_YEAR, forever) and not allowed(LONGEST_YEARS * WEEKS_PER_YEAR + 1, forever)
    assert allowed(0.5 / 7, forever) and not allowed(0.4 / 7, forever)


def test_the_mild_kind_has_a_way_back_and_the_strict_kind_has_none():
    assert could_free(SLIPPED, strict=False) == 90 and could_free(SLIPPED, strict=True) == 0


def test_a_limit_of_90_days_lets_seven_weeks_through_and_stops_seven_years():
    assert allowed(7, 90 / 7) and not allowed(TYPED_WEEKS, 90 / 7)
    assert round(TYPED_WEEKS) == 365 and round(TYPED_WEEKS / 7) == 52
