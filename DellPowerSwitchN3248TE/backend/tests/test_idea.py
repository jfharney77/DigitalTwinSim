"""The N3248TE-ON's one idea: the last cable does nothing until another one fails."""

from itertools import combinations

from app.engine import ACT_PHASE, count, pieces, simulate
from app.facts import MOST_SWITCHES, SOCKETS, SWITCHES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_switch_is_counted_once_on_every_step():
    assert all(s.ledger.total == SWITCHES for s in _act().values())
    assert SWITCHES * SOCKETS == 384


def test_the_same_fault_splits_the_chain_and_not_the_ring():
    assert _rows("A cable in the middle fails") == [5, 3, 0]
    assert _rows("The same cable fails again") == [8, 0, 0]


def test_a_ring_with_one_cut_never_has_two_bosses():
    for n in range(3, MOST_SWITCHES + 1):
        for k in range(1, n + 1):
            assert len(pieces(n, True, frozenset({k}))) == 1


def test_a_chain_with_one_cut_always_has_two_and_so_has_a_ring_with_two():
    for n in range(3, MOST_SWITCHES + 1):
        assert all(len(pieces(n, False, frozenset({k}))) == 2 for k in range(1, n))
        assert all(len(pieces(n, True, frozenset(c))) == 2 for c in combinations(range(1, n + 1), 2))


def test_when_the_boss_dies_the_rest_of_a_ring_stays_together():
    assert _rows("The boss itself fails") == [0, 7, 1]
    for n in range(3, MOST_SWITCHES + 1):
        for dead in range(1, n + 1):
            assert len(pieces(n, True, dead=frozenset({dead}))) == 1


def test_a_restart_for_new_software_takes_every_switch():
    assert _rows("New software, and all restart together") == [0, 0, 8]
    assert count(12, []) == (0, 0, 12)


def test_two_plates_are_orange_only_when_two_bosses_are_alive():
    for s in _act().values():
        tones = {k.region_id: k.tone for k in s.looks}
        clash = s.ledger.rows[0].value > 0 and s.ledger.rows[1].value > 0
        assert (tones["plate-1"] == tones["plate-2"] == "warn") == clash
