"""The cover's one idea: one mishap a year is free, and years can't be saved up or drawn early."""

from itertools import combinations_with_replacement

from app.engine import ACT_PHASE, LATER, MISHAPS, NEVER, TODAY, USED, covered, fall, paid_by_owner, simulate, vouchers
from app.facts import DAMAGED_IN_3_YEARS, FLEET, YEARS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_in_vouchers():
    assert [[int(r.value) for r in s.ledger.rows] for s in _act().values()] == [
        [5, 0, 0], [4, 1, 0], [4, 1, 0], [2, 1, 2], [1, 2, 2], [0, 2, 3]]
    assert [s.readouts[0].value for s in _act().values()] == ["0", "0", "1", "1", "1", "1"]


def test_the_owner_pays_while_four_vouchers_hang_there():
    state = vouchers(YEARS, (1, 1), 1)
    assert state == [USED, LATER, LATER, LATER, LATER] and TODAY not in state and paid_by_owner(YEARS, (1, 1)) == 1


def test_never_more_than_one_voucher_a_year():
    for n in range(0, 5):
        for years in combinations_with_replacement(range(1, YEARS + 1), n):
            state = vouchers(YEARS, years, YEARS + 1)
            assert len(state) == YEARS and state.count(USED) == len(set(years)) == n - paid_by_owner(YEARS, years)


def test_a_voucher_lapses_only_when_its_year_is_over_and_never_comes_back():
    for y in range(1, YEARS + 1):
        seen = [vouchers(YEARS, (), now)[y - 1] for now in range(1, YEARS + 2)]
        assert seen == [LATER] * (y - 1) + [TODAY] + ["lapsed"] * (YEARS + 1 - y)


def test_two_quiet_years_don_t_help_in_the_third():
    assert paid_by_owner(YEARS, (3, 3)) == 1


def test_theft_and_scratches_are_never_covered():
    assert all(covered(k) for k in MISHAPS) and not any(covered(k) for k in NEVER)


def test_three_mishaps_in_three_years_cost_nothing_and_in_one_year_two_bills():
    assert paid_by_owner(YEARS, fall(3, 1)) == 0 and paid_by_owner(YEARS, fall(3, 6)) == 2


def test_the_fleet_sum():
    a_year = FLEET * DAMAGED_IN_3_YEARS / 3
    assert round(a_year) == 35 and round(a_year * YEARS) == 177
    rate = DAMAGED_IN_3_YEARS / 3
    assert FLEET * rate * rate / 2 < 1
