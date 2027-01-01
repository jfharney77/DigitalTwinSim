"""The one idea: as many locks as things, and a third of the things loose, because there are two kinds of slot."""

from app.anatomy import ANATOMY, SCALE
from app.engine import ACT_PHASE, ALL, WHAT_IF, cents, count, held, idle, simulate
from app.facts import DESKS, STANDARD_MM, TABLETS, UNIVERSAL_CENTS, WEDGE_MM


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_all_things_are_the_total_on_every_step():
    assert all(s.ledger.total == ALL == 300 for s in _act().values())


def test_the_five_states():
    assert _rows("The office is new") == [0, 0, 300]
    assert _rows("100 wedge locks for the laptops") == [100, 0, 200]
    assert _rows("As many locks as things") == [200, 100, 0]
    assert _rows("100 of the other kind") == [300, 0, 0]
    assert _rows("20 tablets without a slot") == [280, 20, 0]


def test_a_wedge_lock_never_holds_a_monitor_and_a_standard_one_never_a_laptop():
    for n in range(0, 601, 50):
        assert held(n, 0)[2] == 0 and held(0, n)[0] == 0


def test_the_dock_takes_either_kind():
    assert held(200, 100) == held(100, 200) == (DESKS, DESKS, DESKS)
    assert idle(200, 100) == idle(100, 200) == 0


def test_nobody_holds_more_things_than_there_are_locks():
    for w in (0, 100, 200, 300):
        for s in (0, 50, 100, 200):
            for t in (0, TABLETS, 50):
                assert sum(held(w, s, t)) <= w + s and sum(count(w, s, t)) == ALL


def test_the_prices():
    assert cents(200, 100) == 829_700 and cents(300, 100) == 1_079_600 and cents(300, 0) == 749_700
    assert 300 * UNIVERSAL_CENTS == 1_169_700 and cents(300, 100) - cents(200, 100) == 249_900


def test_the_slots_are_drawn_to_scale():
    for r in ANATOMY.regions:
        if r.kind == "slot":
            assert (round(r.w / SCALE, 6), round(r.h / SCALE, 6)) == (WEDGE_MM if "Wedge" in r.label else STANDARD_MM)


def test_the_panel_has_an_order_with_nothing_loose_and_nothing_left():
    assert [c.key for c in WHAT_IF.cells if "No lock is left over" in c.headline] == ["1-3-0", "2-2-0"]
