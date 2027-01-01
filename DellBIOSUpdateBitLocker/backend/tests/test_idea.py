"""The one idea: the same BIOS passes unnoticed or stops 200 laptops, by whether the lock was told."""

from app.engine import ACT_PHASE, CALLED, MORNING, REINSTALLED, fate, simulate
from app.facts import DIGITS, KEPT, LAPTOPS, MINUTES_A_CALL

TOLD, UNTOLD = "Dell's tool tells the lock first", "The same file, and nobody told the lock"


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(label, region):
    return next(k.text for k in _act()[label].looks if k.region_id == region)


def test_all_laptops_are_the_total_on_every_step():
    assert all(s.ledger.total == LAPTOPS == 200 for s in _act().values())


def test_the_five_states():
    assert _rows("The evening before") == [200, 0, 0]
    assert _rows(TOLD) == [200, 0, 0]
    assert _rows(UNTOLD) == [0, 200, 0]
    assert _rows("185 numbers are found") == [185, 15, 0]
    assert _rows("Fifteen begin again, empty") == [185, 0, 15]


def test_both_messengers_bring_the_same_file():
    assert _look(TOLD, "bios") == _look(UNTOLD, "bios") == "new: 1.2.0"


def test_no_laptop_works_as_before_without_its_number():
    for kept in range(LAPTOPS + 1):
        for stage in (MORNING, CALLED, REINSTALLED):
            assert fate(False, kept, stage)[0] <= kept and sum(fate(False, kept, stage)) == LAPTOPS


def test_without_a_lock_both_messengers_are_equal():
    assert all(fate(told, 0, MORNING, locked=False) == (LAPTOPS, 0, 0) for told in (True, False))


def test_the_telephone_arithmetic():
    assert round(KEPT * MINUTES_A_CALL / 60) == 31 and LAPTOPS * DIGITS == 9600
