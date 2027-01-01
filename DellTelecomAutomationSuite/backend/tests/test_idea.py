"""The suite's one idea: a change by hand never outlasts a round, and a change to the plan reaches everybody."""

from app.engine import ACT_PHASE, START, Fleet, WHAT_IF, change_plan, fail, go_round, mend_by_hand, simulate
from app.facts import MINUTES_A_LOOK, ODD, SERVERS


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_every_server_is_counted_once_on_every_step():
    assert all(sum(r) == SERVERS == 10_000 for r in _rows().values())


def test_the_numbers_of_the_story():
    assert list(_rows().values()) == [[9_961, 39, 0], [9_960, 39, 1], [9_960, 40, 0], [9_999, 0, 1], [10_000, 0, 0], [9_988, 12, 0]]


def test_after_a_round_no_server_differs_and_no_repair_is_left():
    for masts in (0, 1, 7, 500):
        after = go_round(mend_by_hand(fail(START, masts)))
        assert after.different == 0 and after.down == masts


def test_mending_again_after_the_round_only_lasts_until_the_next():
    once = go_round(mend_by_hand(fail(START)))
    assert go_round(mend_by_hand(once)) == once


def test_a_changed_plan_reaches_all_and_the_next_round_leaves_it_alone():
    right = change_plan(go_round(mend_by_hand(fail(START))))
    assert right == Fleet(SERVERS, 0, 0, 0) == go_round(right)


def test_only_plan_and_putting_back_together_leave_everything_right():
    whole = {c.key for c in WHAT_IF.cells if c.ledger.rows[0].value == SERVERS}
    assert whole == {f"1-0-{i}" for i in range(4)}


def test_the_share_and_the_hours_that_are_quoted():
    assert (ODD + 1) / SERVERS == 0.004 and round(SERVERS * MINUTES_A_LOOK / 60) == 833
