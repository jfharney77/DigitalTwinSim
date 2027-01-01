"""Stealth Mode's one idea: the list decides what goes silent, and a dark laptop does not show what was forgotten."""

from itertools import combinations

from app.engine import ACT_PHASE, ALL, FIRST_LIST, noticed, silent, simulate
from app.facts import FUNCTIONS, RADIOS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_nine_functions_on_every_step():
    assert len(FUNCTIONS) == 9 and all(s.ledger.total == 9 for s in _act().values())


def test_the_button_changes_only_what_is_ticked():
    for n in range(10):
        for ticked in combinations(FUNCTIONS, n):
            assert silent(frozenset(ticked), True) == set(ticked)
            assert not silent(frozenset(ticked), False)


def test_the_eye_never_notices_a_radio():
    for n in range(6):
        for forgotten in combinations(RADIOS, n):
            eye, ear, _ = noticed(silent(ALL - set(forgotten), True))
            assert eye == ear == []


def test_both_nights_look_the_same_and_the_ledger_tells_them_apart():
    first, second = noticed(silent(FIRST_LIST, True)), noticed(silent(ALL, True))
    assert first[0] == second[0] and first[1] == second[1] and first[2] == ["mobile", "bluetooth"] and second[2] == []
    assert _rows("Night, and the button is pressed") == [7, 2, 0]
    assert _rows("The list finished, and pressed again") == _rows("Someone finds a dead laptop") == [9, 0, 0]


def test_a_restart_needs_the_switch():
    assert not silent(ALL, True, restarted=True, keep=False)
    assert silent(ALL, True, restarted=True, keep=True) == ALL
    assert _rows("A restart, and it all comes back") == [0, 9, 0]


def test_gps_is_on_the_list_and_never_found_by_the_receiver():
    assert "gps" in FUNCTIONS and noticed(silent(ALL - {"gps"}, True)) == ([], [], [])


def test_a_wire_carries_something_only_from_a_ticked_box():
    wires = {n.target for n in _act()["Night, and the button is pressed"].lines if n.source == "list" and n.moving}
    assert wires == FIRST_LIST
