"""The mouse's one idea: it is let in for its certificate, and the finger it knows stays in it."""

from app.engine import ACT_PHASE, NOBODY, WHAT_IF, answer, mouse, office, old_reader, sign_in, simulate, tally
from app.facts import PEOPLE, PRICE


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_people_add_to_100_on_every_step():
    assert all(sum(r) == PEOPLE == 100 for r in _rows().values()) and len(NOBODY) == 100


def test_the_counts_of_each_step():
    assert list(_rows().values()) == [[0, 0, 100], [0, 40, 60], [100, 0, 0], [90, 0, 10], [90, 10, 0]]


def test_only_yes_or_no_ever_goes_over_the_cable():
    said = {answer(r, f) for r in (mouse(1), old_reader(2), mouse()) for f in range(4)}
    assert said == {"yes", "no"}
    labels = {n.label for s in simulate() for n in s.lines if n.source == "chip"}
    assert labels == {"yes", "no"}


def test_a_reader_without_papers_never_signs_anyone_in_while_the_protection_is_on():
    assert all(sign_in(old_reader(*range(100)), p, True) == "pin" for p in range(100))
    assert sign_in(old_reader(7), 7, False) == "open"


def test_a_mouse_opens_for_the_finger_that_was_set_up_and_no_other():
    assert sign_in(mouse(1), 1, True) == "protected" and sign_in(mouse(1), 2, True) == "pin"


def test_the_protection_is_off_for_everybody_at_that_pc():
    assert sign_in(mouse(1), 1, False) == "open", "even a mouse with papers isn't protected there"


def test_the_office_always_has_100_desks():
    for mice in (0, 40, 70, 100):
        for movers in (0, 10, 30, 60):
            for then in ("pin", "enroll", "old"):
                assert sum(tally(office(mice, movers, then))) == PEOPLE
    assert tally(office(100, 60, "enroll")) == (100, 0, 0)
    assert PEOPLE * PRICE == 4500 and "$4,500" in WHAT_IF.cells[-1].headline
