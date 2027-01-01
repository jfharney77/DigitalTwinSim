"""The one idea: a PC holds only what checks an order, so nothing found on it gives one."""

from itertools import product

from app.engine import ACT_PHASE, PER_CELL, WHAT_IF, obeys, simulate, sort_pcs
from app.facts import MAX_ORDER_KEYS, PCS, REACHED


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_sorts_the_same_thousand_pcs():
    assert all(s.ledger.total == PCS == 1000 and sum(r.value for r in s.ledger.rows) == PCS for s in _act().values())


def test_an_order_needs_the_right_address_a_new_number_and_the_seal():
    assert [c for c in product((True, False), repeat=3) if obeys(*c)] == [(True, True, True)]


def test_the_found_order_moves_nobody():
    assert _rows("A found order opens nothing") == _rows("The first order: no start from USB") == [900, 0, 100]


def test_no_step_puts_the_private_key_on_a_pc():
    assert all(r.value == "0" for s in _act().values() for r in s.readouts if r.label == "private keys on the PCs")


def test_without_a_key_nobody_moves_from_waiting_to_done():
    assert _rows("The safe is lost, and nobody can seal") == [0, 900, 100]
    assert all(sort_pcs(n, False)[0] == 0 for n in range(0, PCS + 1, 50))
    lost = [c for c in WHAT_IF.cells if c.key.endswith("-0-1")]
    assert lost and all(c.ledger.rows[0].value == 0 for c in lost)


def test_a_second_key_saves_the_day_and_seven_is_the_most():
    assert _rows("The same day, with a second safe") == [REACHED, 0, PCS - REACHED]
    assert next(c for c in WHAT_IF.cells if c.key == "3-1-1").ledger.rows[0].value == 900
    assert MAX_ORDER_KEYS == 7


def test_the_squares_show_every_pc():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "pcs").cells
        assert sum(c.count for c in cells) * PER_CELL == PCS
