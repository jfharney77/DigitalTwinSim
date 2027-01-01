"""TechDirect's one idea: the form is quick because nobody asks, so it is right for what you know."""

from app.engine import ACT_PHASE, WHAT_IF, forms, hours, simulate, wrong_parts
from app.facts import CALL_MIN, FAMILIAR, FAULTS, FORM_MIN, NOT_COVERED


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _reading(s, region):
    return next(k.text for k in s.looks if k.region_id == region)


def test_the_faults_add_to_100_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[97, 3, 0], [90, 10, 0], [97, 3, 0], [92, 3, 5], [60, 40, 0]]
    assert all(s.ledger.total == FAULTS == 100 for s in _act())


def test_the_hours_come_from_the_two_times_and_the_two_roads():
    assert (FORM_MIN, CALL_MIN) == (3, 27)
    assert [hours(0, 100), hours(100, 0), hours(80, 20)] == [45, 5, 13]
    assert [_reading(s, "hours") for s in _act()] == ["45 hours", "5 hours", "13 hours", "13 hours", "no hours"]


def test_fewer_questions_never_make_more_parts_right():
    for familiar in range(0, 101, 20):
        asked, sorted_, none = (wrong_parts(familiar, road) for road in ("none", "familiar", "all"))
        assert asked == sorted_ <= none, familiar


def test_sorting_is_never_slower_than_the_telephone():
    for familiar in range(0, 101, 20):
        assert hours(forms(familiar, "familiar"), FAULTS - familiar) <= hours(0, FAULTS)
    assert forms(FAMILIAR, "familiar") == 80


def test_what_dell_leaves_out_goes_by_telephone():
    s = next(s for s in _act() if s.ledger.rows[2].value)
    calls = int(_reading(s, "ring-up").split()[0])
    assert s.ledger.rows[2].value == NOT_COVERED <= calls


def test_the_panel_rewards_sorting():
    said = {c.key: (c.tone, c.ledger.rows[1].value) for c in WHAT_IF.cells}
    assert said["4-0-1"] == ("warn", 10) and said["4-1-1"] == ("second", 3) and said["4-2-1"] == ("good", 3)
