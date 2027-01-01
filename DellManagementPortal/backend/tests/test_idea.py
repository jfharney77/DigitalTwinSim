"""The portal's one idea: one leak opens one PC, and the list that made it so becomes the thing to lose."""

import pytest

from app.engine import (ACT_PHASE, AFTER_SALE, ALL_LISTED, ENDED, RULED, START, WHAT_IF, Fleet, end_subscription, one_leak_opens, remove, send_rule, simulate)
from app.facts import PCS, SOLD


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_a_thousand_pcs_on_every_step():
    assert all(s.ledger.total == PCS == 1000 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert _rows("The old way: one password, shared") == [0, 100, 0, 900]
    assert _rows("The rule goes out") == [900, 100, 0, 0]
    assert _rows("The old password is taken away") == _rows("One password gets out") == [1000, 0, 0, 0]
    assert _rows("Fifty PCs are sold") == [950, 0, 50, 0]
    assert _rows("The subscription ends") == [0, 0, 1000, 0]


def test_one_leak_opens_a_hundred_and_then_one():
    assert [one_leak_opens(f) for f in (START, RULED, ALL_LISTED, AFTER_SALE, ENDED)] == [100, 100, 1, 1, 1]


@pytest.mark.parametrize("old", [0, 1, 100, 1000])
def test_the_rule_never_changes_a_pc_that_has_a_password(old):
    before = Fleet(old=old, unlisted=7, listed=3, bare=5)
    after = send_rule(before)
    assert (after.old, after.unlisted) == (old, 7) and after.listed == 8 and after.bare == 0


def test_removing_a_pc_never_removes_its_password_and_clearing_first_does():
    assert remove(ALL_LISTED, SOLD) == Fleet(listed=950, unlisted=50)
    assert remove(ALL_LISTED, SOLD, cleared_first=True) == Fleet(listed=950, bare=50)


def test_the_end_of_the_list_changes_no_pc():
    assert end_subscription(AFTER_SALE).unlisted == AFTER_SALE.listed + AFTER_SALE.unlisted


def test_nobody_is_locked_out_with_a_copy_or_after_clearing():
    said = {c.key: c.headline for c in WHAT_IF.cells}
    assert "nobody can look up" in said["1-0-1"] and "the copy says" in said["1-0-2"] and "no password any more" in said["1-0-3"]
