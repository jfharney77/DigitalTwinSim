"""One idea: the file asks for a state, so running it twice is the same as running it once."""

from app.engine import ACT_PHASE, START, WHAT_IF, return_of, rewrite, rounds, run, simulate
from app.facts import AWAY, DIFFERENT, SERVERS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(label):
    return [r.value for s in _act() if s.label == label for r in s.ledger.rows]


def _restarted(label):
    return next(int(r.value) for s in _act() if s.label == label for r in s.readouts if r.label == "restarted in this run")


def _every_fleet():
    return [(a, d, SERVERS - a - d) for a in range(0, SERVERS + 1, 5) for d in range(0, SERVERS - a + 1, 5)]


def test_every_server_is_counted_on_every_step():
    assert all(s.ledger.total == SERVERS == 200 for s in _act())


def test_a_second_run_restarts_nobody_from_any_starting_state():
    for fleet in _every_fleet():
        after, _ = run(fleet)
        again, restarted = run(after)
        assert again == after and restarted == 0


def test_a_trial_changes_no_server():
    for fleet in _every_fleet():
        assert run(fleet, trial=True) == (fleet, 0)


def test_waiting_for_the_next_restart_restarts_nobody_and_leaves_them_different():
    for fleet in _every_fleet():
        after, restarted = run(fleet, now=False)
        assert restarted == 0 and after[1] == fleet[1]


def test_the_story_has_the_numbers_of_the_spec():
    assert START == (160, 35, 5) and (DIFFERENT, AWAY) == (35, 5)
    assert _rows("A trial run touches nothing") == [160, 35, 5]
    assert _rows("The real run, in the middle of the day") == _rows("The same run again changes nothing") == [195, 0, 5]
    assert [_restarted(s.label) for s in _act()] == [0, 35, 0, 5, 200, 0]


def test_the_wrong_word_ends_with_perfect_counters():
    assert _rows("One wrong word reaches everybody") == [200, 0, 0]
    assert run(rewrite((200, 0, 0))) == ((200, 0, 0), 200)
    assert _rows("Try it first, and say when") == [0, 200, 0]


def test_those_who_missed_a_run_are_picked_up_by_the_next():
    assert run(return_of((195, 0, 5))) == ((200, 0, 0), 5)


def test_five_at_a_time_makes_seven_rounds_and_forty():
    assert (rounds(35), rounds(200), rounds(0), rounds(6)) == (7, 40, 0, 2)


def test_in_the_panel_twice_ends_where_once_did():
    cells = {c.key: [r.value for r in c.ledger.rows] for c in WHAT_IF.cells}
    assert all(cells[f"1-{m}-{o}"] == cells[f"2-{m}-{o}"] for m in range(2) for o in range(5))
