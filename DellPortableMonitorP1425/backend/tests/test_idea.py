"""The P1425's one idea: the charger's step down through the screen is larger than what the screen uses."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, battery, pass_on, simulate, split
from app.facts import LAPTOP_W, MOST_PASS_ON_W, SCREEN_MAX_W

SIZES = (20, 45, 65, 90, 100, 130)


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_shares_of_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 0, 0], [7, 7.5, 5.5], [7, 45, 13], [7, 58, 0], [7, 65, 18]]
    assert [s.ledger.total for s in _act()] == [0, 20, 65, 65, 90]


def test_shares_add_to_the_charger_whatever_it_is():
    for size in SIZES:
        for through in (True, False):
            assert sum(split(size, through)) == size and min(split(size, through)) >= 0


def test_never_more_than_65_through_the_screen():
    assert max(pass_on(s) for s in SIZES) == MOST_PASS_ON_W == 65


def test_the_step_comes_from_dells_list_and_is_always_larger_than_the_screens_use():
    for size in SIZES:
        assert size - pass_on(size) > SCREEN_MAX_W and pass_on(size) != size - SCREEN_MAX_W


@pytest.mark.parametrize("size", [30, 40, 60, 80])
def test_sizes_that_dell_does_not_list_are_refused(size):
    with pytest.raises(ValueError):
        pass_on(size)


def test_without_a_charger_the_laptops_battery_pays_for_both():
    assert battery(0, True) == battery(0, False) == -(LAPTOP_W + SCREEN_MAX_W)


def test_fifty_watts_is_where_the_two_ways_part():
    assert battery(65, True, 50) < 0 < battery(65, False, 50)
    assert next(c.tone for c in WHAT_IF.cells if c.key == "3-0-3") == "warn"
    assert next(c.tone for c in WHAT_IF.cells if c.key == "3-1-3") == "good"
