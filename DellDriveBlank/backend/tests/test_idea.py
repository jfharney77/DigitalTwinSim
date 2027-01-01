"""The drive blank's one idea: an open slot takes the air away from the drives, and more fan doesn't change the shares."""

import pytest

from app.engine import ACT_PHASE, BEST, ENOUGH, fan_power, for_each, shares, simulate
from app.facts import DRIVES, SLOTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_all_the_air_is_accounted_for():
    assert all(s.ledger.total == 100 for s in _act().values())
    assert _rows("A full server, for comparison") == [75, 0, 25]
    assert _rows("Eight drives, 16 blanks") == [50, 0, 50]
    assert _rows("The blanks are back, and one drive is out") == [36.8, 21.1, 42.1]


@pytest.mark.parametrize("through_open", [1, 2, 4, 8])
@pytest.mark.parametrize("drives", [1, 7, 8, 16, 23])
def test_taking_out_a_blank_never_helps_a_drive(drives, through_open):
    air = [for_each(drives, n, through_open=through_open) for n in range(SLOTS - drives + 1)]
    assert all(b < a for a, b in zip(air, air[1:]))


def test_with_every_slot_closed_no_air_goes_through_open_slots():
    assert all(shares(n, 0)[1] == 0 for n in range(1, SLOTS + 1))


def test_without_the_blanks_a_drive_has_a_fifth():
    assert _rows("The blanks stay on the shelf") == [10, 80, 10]
    assert for_each(DRIVES, SLOTS - DRIVES) == pytest.approx(BEST / 5)


def test_twice_the_speed_costs_eight_times_the_power_and_is_not_enough():
    assert _rows("The fans turn twice as fast") == _rows("The blanks stay on the shelf")
    assert fan_power(2) == 8
    assert for_each(DRIVES, SLOTS - DRIVES, speed=2) < ENOUGH < BEST


def test_a_page_says_that_the_shares_are_a_model():
    from app.anatomy import ANATOMY
    assert "model" in ANATOMY.overview and all(s.ledger.basis == "illustrative" for s in _act().values())


def test_half_the_blanks_missing_leaves_about_a_third():
    assert for_each(8, 8) / BEST == pytest.approx(1 / 3)
    assert shares(8, 8)[1] == 66.7
