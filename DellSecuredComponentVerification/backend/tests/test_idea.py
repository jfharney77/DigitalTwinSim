"""The one idea: the list is closed at the factory, so later repairs look like thefts."""

from app.engine import ACT_PHASE, CHANGED_ON_THE_ROAD, REPAIRED, WHAT_IF, compare, simulate
from app.facts import LISTED, PARTS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_the_steps_read_as_the_spec_has_them():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act()] == [(33, 0, 0), (0, 0, 33), (33, 0, 0), (32, 1, 0), (30, 3, 0), (30, 3, 0)]
    assert all(s.ledger.total == LISTED == 33 for s in _act())


def test_the_signed_list_never_changes():
    lists = [_look(s, "signed-list") for s in _act()]
    assert all(k == lists[0] for k in lists) and sum(c.count for c in lists[0].cells) == LISTED


def test_the_changed_parts_are_the_ones_the_story_names():
    assert len(REPAIRED) == 3 and sum(i < PARTS["drives"] for i in REPAIRED) == 2
    assert all(PARTS["drives"] <= i < PARTS["drives"] + PARTS["memory"] for i in (*CHANGED_ON_THE_ROAD, REPAIRED[-1]))


def test_what_is_drawn_in_the_server_is_what_the_list_says():
    for s in _act():
        orange = sum(c.count for r in PARTS for c in _look(s, r).cells if c.tone == "warn")
        assert orange == s.ledger.rows[1].value


def test_who_changed_a_part_never_changes_a_number():
    by_key = {c.key: tuple(r.value for r in c.ledger.rows) for c in WHAT_IF.cells}
    for key, rows in by_key.items():
        changed, _, trade = key.split("-")
        assert rows == by_key[f"{changed}-0-{trade}"]


def test_two_modules_that_trade_places_match_unless_the_order_is_minded():
    assert compare((), traded=2) == (33, 0)
    assert compare((), traded=2, mind_order=True) == (31, 2)
