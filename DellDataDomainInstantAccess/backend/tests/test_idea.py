"""Instant Access's one idea: 64 machines run at once with nothing copied back, and they are guests."""

from app.engine import ACT_PHASE, days_left, for_each, outcome, simulate, start
from app.facts import DAYS, MACHINES, PLACES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_there_are_80_machines_on_every_step():
    assert all(s.ledger.total == MACHINES == 80 for s in _act().values())


def test_the_trace_is_the_spec_s_table():
    assert [_rows(label) for label in _act()] == [[0, 0, 80], [0, 64, 16], [20, 60, 0], [75, 5, 0], [75, 0, 5]]


def test_the_store_never_holds_more_than_64():
    assert all(s.ledger.rows[1].value <= PLACES for s in _act().values())
    for down in range(0, 200, 7):
        for guests in range(PLACES + 1):
            left, now = start(down, guests)
            assert now <= PLACES and left + now == down + guests and left >= 0


def test_a_machine_that_moves_out_never_stops():
    steps = list(_act().values())
    running = [s.ledger.rows[0].value + s.ledger.rows[1].value for s in steps]
    assert running[1] < running[2] == running[3] == MACHINES


def test_the_stay_ends_after_seven_days_unless_extended():
    assert days_left(1) == DAYS and days_left(8) == 0
    assert outcome(40, 8, 7) == (0, 40, 0) and outcome(40, 10, 7) == (0, 0, 40)
    assert outcome(40, 10, 14) == (0, 40, 0)


def test_the_speed_for_each_guest_is_worked_out():
    assert for_each(64) == 1840 and for_each(5) == 23_600


def test_the_assumed_end_is_called_an_assumption():
    assert "assum" in _act()["The seven days are over"].description
