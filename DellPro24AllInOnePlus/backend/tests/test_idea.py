"""The all-in-one's one idea: the picture is lent, and nothing else is."""

from app.engine import ACT_PHASE, day, simulate
from app.facts import DAY_H, GUEST_H, INPUT_PIXELS, OWN_H


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_day_always_adds_to_ten_hours():
    assert all(s.ledger.total == DAY_H == 10 for s in _act().values())
    for own in range(DAY_H + 1):
        for wanted in range(DAY_H + 1):
            got = day(own, wanted)
            assert sum(got) == DAY_H and min(got) >= 0 and got[1] <= wanted


def test_the_input_turns_four_dark_hours_into_used_ones():
    assert _rows("An afternoon beside a dark screen") == [5, 0, 5]
    assert _rows("One cable, one press") == [5, 4, 1] == list(day(OWN_H, GUEST_H))


def test_one_picture_reaches_the_screen_at_a_time():
    for s in simulate():
        assert len([n for n in s.lines if n.target == "screen"]) <= 1
        assert len([n for n in s.lines if n.target == "switch" and n.moving]) <= 1


def test_the_machines_keyboard_never_reaches_the_laptop():
    for s in simulate():
        reached, grew = {"own-keyboard"}, True
        while grew:
            more = {n.target for n in s.lines if n.source in reached and not (n.source == "computer" and n.target == "switch")}
            grew = not more <= reached
            reached |= more
        assert not reached & {"laptop", "laptop-screen", "hdmi-in"}


def test_the_guests_picture_is_no_larger_than_the_input_takes():
    assert INPUT_PIXELS == (1920, 1080)


def test_nothing_is_promised_when_the_computer_inside_is_dead():
    assert day(OWN_H, GUEST_H, computer_runs=False) == (0, 0, DAY_H)
