"""The KB525C's one idea: its four meeting keys only ask, and one of those they ask has stopped listening."""

from itertools import product

from app.engine import ACT_PHASE, ENDED, WORKS, pair, pairs, shortcuts_work, simulate, types
from app.facts import KEYS, PAIRS, SHORTCUTS, TEAMS_LAST_DAY


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_eight_pairs_on_every_step():
    assert PAIRS == 8 and all(s.ledger.total == 8 for s in _act().values())
    assert [_rows(label) for label in _act()] == [[0, 8, 0], [8, 0, 0], [0, 8, 0], [4, 0, 4], [4, 0, 4]]


def test_a_pair_works_only_when_every_gate_is_open():
    for program, software, desktop in product(("Zoom", "Teams"), (False, True), (False, True)):
        assert (pair(program, "2026-03-01", software, desktop) == WORKS) == (software and desktop)


def test_what_has_ended_never_works_again():
    assert pair("Teams", TEAMS_LAST_DAY, True, True) == WORKS, "the last day itself still works"
    for day in ("2026-07-01", "2026-12-30", "2030-01-01"):
        for software, desktop in product((False, True), repeat=2):
            assert pair("Teams", day, software, desktop) == ENDED
        assert pair("Zoom", day, True, True) == WORKS


def test_typing_works_on_every_step():
    assert types("2030-01-01", False, False)
    assert all({k.region_id: k.text for k in s.looks}["letters"] == "types" for s in _act().values())


def test_shortcuts_replace_three_keys_and_only_with_teams_in_front():
    assert set(KEYS) - set(SHORTCUTS) == {"chat"}
    assert shortcuts_work(True, True, True) == 3 and shortcuts_work(True, True, False) == 0
    assert _rows("Three shortcuts on other keys") == _rows("The way in to Teams is taken away"), "a shortcut brings no touch key back"


def test_the_strip_shows_the_same_pairs_as_the_ledger():
    assert pairs("2026-07-07", True, True) == [WORKS] * 4 + [ENDED] * 4
