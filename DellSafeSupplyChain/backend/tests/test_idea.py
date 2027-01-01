"""The one idea: a seal tells something only to somebody who looks, and two seals answer more than one."""

from app.engine import ACT_PHASE, looks_needed, simulate, split
from app.facts import BOXES_ON_A_PALLET, PALLETS, PCS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _cells(s, region):
    return {c.tone: c.count for k in s.looks if k.region_id == region for c in k.cells}


def test_ten_pallets_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 0, 10], [10, 0, 0], [9, 1, 0], [10, 0, 0], [3, 0, 7]]
    assert all(s.ledger.total == PALLETS for s in _act())


def test_a_broken_seal_never_becomes_whole_again():
    third, inner = _act()[2], _act()[3]
    assert _cells(third, "pallets")["warn"] == _cells(inner, "pallets")["warn"] == 1


def test_without_somebody_who_looks_no_pallet_is_ever_in_order():
    for outer in (False, True):
        for inner in (False, True):
            for opened in range(4):
                assert split(outer, inner, opened, 0) == (0, 0, PALLETS)


def test_two_seals_need_sixty_looks_where_one_needs_five_hundred():
    assert looks_needed(True, True, 1, PALLETS) == PALLETS + BOXES_ON_A_PALLET == 60
    assert looks_needed(False, True, 1, PALLETS) == PCS == 500
    assert split(True, True, 1, PALLETS) == split(False, True, 1, PALLETS) == (PALLETS, 0, 0)


def test_a_pallet_seal_alone_leaves_the_question_open():
    assert split(True, False, 1, PALLETS) == (9, 1, 0)


def test_nothing_ever_reaches_the_phone():
    assert all("phone" not in (n.source, n.target) for s in simulate() for n in s.lines)


def test_an_unseen_pallet_is_worth_no_more_than_one_without_seals():
    friday, none = _act()[4], _act()[0]
    assert _cells(friday, "known")["off"] == 7 and _cells(none, "known") == {"off": 10}
