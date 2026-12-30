"""The P5525QC's one idea: one mains lead for screen and computer, and both hang on it."""

from app.engine import ACT_PHASE, count, mains_at_the_wall, place, running, simulate
from app.facts import BEHIND, LEADS, ROOM


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_seven_leads_on_every_step_and_none_vanishes():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[4, 0, 3]] + [[3, 3, 1]] * 4
    assert all(s.ledger.total == len(LEADS) == 7 and len(s.lines) == 7 for s in _act())


def test_mains_leads_go_from_two_to_one():
    assert (mains_at_the_wall(False), mains_at_the_wall(True)) == (2, 1)


def test_pulling_the_one_lead_stops_both_and_in_the_usual_room_only_the_screen():
    assert running(True, "screen-mains") == (False, False)
    assert running(False, "screen-mains") == (False, True)
    for in_holder in (False, True):
        assert running(in_holder, "computer") == running(in_holder, "computer-mains") == (True, False)


def test_the_visitors_lead_is_never_behind_the_screen():
    assert place("visitor", False) == place("visitor", True) == ROOM


def test_what_goes_behind_is_the_computers_mains_picture_and_usb():
    assert {n for n in LEADS if place(n, True) == BEHIND} == {"computer-mains", "picture", "usb"} and count(True)[1] == 3
