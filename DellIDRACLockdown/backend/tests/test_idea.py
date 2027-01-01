"""The lock's one idea: it refuses the wrong change and the right one alike."""

from app.engine import ACT_PHASE, ALLOWED, BLOCKED, WHAT_IF, _answer, carried_out, simulate
from app.facts import SERVERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _errors(label):
    return _act()[label].readouts[0].value


def test_fifty_servers_on_every_step():
    assert all(s.ledger.total == SERVERS == 50 for s in _act().values())


def test_a_locked_server_refuses_every_change_through_idrac_whether_older_or_newer():
    assert not any(carried_out(c, locked=True) for c in BLOCKED)
    assert all(carried_out(c, locked=False) for c in BLOCKED)


def test_the_wrong_and_the_right_command_get_the_same_answer():
    assert _errors("The wrong command, at two in the morning") == _errors("The right command gets the same answer") == "50"
    assert _rows("The right command gets the same answer") == [0, 50, 0]


def test_a_restart_always_works():
    assert "restart" in ALLOWED and all(carried_out("restart", locked) for locked in (True, False))


def test_the_evening_and_the_night_after():
    assert _rows("An evening of unlocking") == [32, 16, 2]
    assert _errors("The script comes back") == "48" and _act()["The script comes back"].readouts[1].value == "2"


def test_taking_the_lock_off_is_always_a_step_of_its_own():
    page, said, _ = _answer("update", 0, False)
    assert [r.value for r in page.rows] == [0, 50, 0] and "refused by all 50" in said
    page, said, _ = _answer("update", 0, True)
    assert [r.value for r in page.rows] == [50, 0, 0] and "50 locks had to come off" in said
    assert len(WHAT_IF.cells) == 8 * 4 * 2
