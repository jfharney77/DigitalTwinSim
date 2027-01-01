"""Zero-touch deployment's one idea: a switch does what the answer says, and nobody is there."""

from app.engine import ACT_PHASE, WHAT_IF, hours, outcome, simulate
from app.facts import MINUTES_BY_HAND, PREPARE_MINUTES, SWITCHES


def _rows(label):
    return [r.value for s in simulate() if s.label == label for r in s.ledger.rows]


def _cells(way, slip):
    return [c for c in WHAT_IF.cells if c.key.startswith(f"{way}-{slip}-")]


def test_every_switch_is_counted_on_every_step():
    assert all(s.ledger.total == SWITCHES == 40 for s in simulate() if s.phase == ACT_PHASE)


def test_without_option_240_no_switch_is_set_up():
    assert _rows("If the extra line is missing") == [0, 0, 40]
    assert all(outcome(n, False, True)[0] == 0 for n in range(1, 101))


def test_with_it_all_are_and_nothing_was_typed():
    assert _rows("With the line there, nobody was needed") == [40, 0, 0]
    assert all(s.readouts[0].value == "nothing" for s in simulate() if s.phase == ACT_PHASE)


def test_switches_that_read_the_same_file_are_all_right_or_all_wrong():
    for n in (1, 8, SWITCHES):
        assert outcome(n, True, True) == (n, 0) and outcome(n, True, False) == (0, n)
    assert _rows("One wrong digit, forty times") == [0, 0, 40]


def test_a_stranger_gets_one():
    assert _rows("A stranger answers one of them") == [39, 0, 1]


def test_a_switch_that_does_not_ask_cannot_be_changed_by_an_answer():
    for nothing, stranger in zip(_cells(2, 0), _cells(2, 2)):
        assert [r.value for r in nothing.ledger.rows] == [r.value for r in stranger.ledger.rows]


def test_ten_hours_by_hand_and_even_at_eight():
    assert hours(SWITCHES * MINUTES_BY_HAND) == "10 hours"
    assert PREPARE_MINUTES / MINUTES_BY_HAND == 8
