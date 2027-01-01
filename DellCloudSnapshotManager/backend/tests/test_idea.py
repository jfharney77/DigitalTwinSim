"""Cloud Snapshot Manager's one idea: a machine is saved for the word it carries, and one letter leaves it out."""

from app.engine import ACT_PHASE, BY_WORD, LIST, WHAT_IF, Machine, means, mistyped, next_run, night, simulate, tally
from app.engine import _FIELDS as FIELDS
from app.facts import AT_FIRST, IN_ALL, MISTYPED, WORD, WRONG


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_machines_add_to_400_on_every_step():
    assert all(sum(r.value for r in s.ledger.rows) == IN_ALL == 400 for s in _act().values())


def test_the_counts_of_each_step():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[300, 0, 100], [300, 100, 0], [380, 20, 0], [400, 0, 0], [250, 150, 0]]


def test_a_machine_without_the_exact_word_is_never_saved_by_a_plan_that_goes_by_a_word():
    for field in FIELDS.values():
        saved = set(night(BY_WORD, field)[0])
        assert all(m.label == WORD for m in field if m.n in saved)
    assert not means(BY_WORD, Machine(1, True, WRONG)) and means(BY_WORD, Machine(1, True, WRONG), exact=False)


def test_the_list_never_learns_of_a_new_machine():
    assert tally(LIST, FIELDS["later"]) == (AT_FIRST, 100, 0)


def test_the_night_after_the_tidying_shows_no_error():
    jobs, failed = night(BY_WORD, FIELDS["renamed"])
    assert len(jobs) == 250 and failed == 0
    looks = {k.region_id: k.text for k in _act()["A team tidies up its labels"].looks}
    assert looks["nightly-report"] == "no errors" and looks["left-out"] == "nobody asks"


def test_a_new_machine_is_first_saved_at_the_next_run():
    tuesday_three = 24 + 15
    assert next_run(tuesday_three) == 48 + 2 and next_run(1) == 2 and next_run(3) == 26
    assert all(next_run(h) >= h for h in range(100))


def test_the_wrong_labels_are_spread_and_counted():
    for n in (0, 5, 20, 50, 100):
        assert len(mistyped(n)) == n and all(0 <= m < IN_ALL for m in mistyped(n))
    assert MISTYPED == 20


def test_the_capital_letter_costs_nothing_on_the_other_cloud():
    saved = {c.key: c.ledger.rows[0].value for c in WHAT_IF.cells}
    assert saved["1-2-0"] == 380 and saved["2-2-0"] == 400 and saved["2-2-1"] == 380 and saved["0-2-0"] == 300
