"""SmartConnect's one idea: a failed node's callers split up only if it had several addresses."""

import pytest

from app.engine import ACT_PHASE, after_failure, callers, homes, simulate, writers_cut_off
from app.facts import ADDRESSES_EACH, CALLERS, NODES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _all(at):
    return sorted(a for mine in at.values() for a in mine)


def test_every_step_accounts_for_600_callers():
    assert all(s.ledger.total == CALLERS == 600 for s in _act().values())


def test_the_steps_read_as_dells_example_says():
    assert [_rows(label) for label in _act()] == [[150] * 4, [300, 150, 150, 0], [150] * 4, [200, 200, 200, 0], [150] * 4]


@pytest.mark.parametrize("each", (1, 2, 3, 5, 6))
def test_a_failure_moves_addresses_and_never_loses_one(each):
    before = homes(each)
    for dead in range(1, NODES + 1):
        after = after_failure(before, dead)
        assert _all(after) == _all(before) == list(range(1, NODES * each + 1)) and after[dead] == []
        assert sum(callers(after, each)) == CALLERS


def test_in_a_fixed_pool_no_address_moves():
    assert after_failure(homes(3), 4, movable=False) == homes(3)


def test_with_three_addresses_no_single_failure_puts_more_than_200_on_a_node():
    assert ADDRESSES_EACH == 3
    assert all(max(callers(after_failure(homes(3), dead), 3)) == 200 for dead in range(1, NODES + 1))


def test_three_is_the_fewest_that_splits_evenly_and_five_does_not():
    even = {k: len({v for v in callers(after_failure(homes(k), 4), k) if v}) == 1 for k in (1, 2, 3, 5, 6)}
    assert even == {1: False, 2: False, 3: True, 5: False, 6: True}


def test_each_move_cuts_off_about_15_windows_writers():
    assert writers_cut_off(150) == 15 and writers_cut_off(0) == 0
