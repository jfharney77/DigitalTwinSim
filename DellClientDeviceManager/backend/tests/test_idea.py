"""Client Device Manager's one idea: a bad update breaks only the PCs that go first."""

from app.engine import ACT_PHASE, REST, count, reaches_rest, simulate
from app.facts import BLOCK_DAY, FIRST, MAX_WAIT_DAYS, PCS, WAIT_DAYS


def _rows(label):
    return [r.value for s in simulate() if s.label == label for r in s.ledger.rows]


def test_every_pc_is_counted_on_every_step():
    assert all(s.ledger.total == PCS == 1000 for s in simulate() if s.phase == ACT_PHASE)


def test_the_same_fault_breaks_120_or_6():
    assert _rows("Everybody at once, and it is faulty") == [880, 120, 0]
    assert _rows("Fifty go first") == [44, 6, 950]


def test_nobody_in_the_large_group_gets_an_update_that_is_too_young():
    for wait in range(1, MAX_WAIT_DAYS + 1):
        assert not any(reaches_rest(age, wait, None) for age in range(wait)) and reaches_rest(wait, wait, None)


def test_a_blocked_update_never_arrives_even_when_its_days_are_over():
    assert not any(reaches_rest(age, WAIT_DAYS, BLOCK_DAY) for age in range(200))


def test_no_waiting_is_the_old_way():
    assert reaches_rest(0, 0, None) and count(FIRST, True, True) == count(PCS, True, True) == (880, 120, 0)


def test_blocking_takes_the_update_off_no_pc():
    assert _rows("IT blocks it for everybody") == [44, 0, 956]


def test_the_urgent_repair_waits_and_the_price_is_13300_days():
    assert _rows("An urgent repair waits as well") == [50, 0, 950]
    assert REST * WAIT_DAYS == 13_300
