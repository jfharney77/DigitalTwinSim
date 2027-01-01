"""The import's one idea: until the last button the old system lacks nothing, so one can turn back."""

from app.engine import ACT_PHASE, WHAT_IF, ready, simulate, standing
from app.facts import VOLUME_TB

COPIED = [n / 2 for n in range(2 * VOLUME_TB + 1)]
WRITTEN = range(0, 6)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_is_the_one_told():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[10, 0, 0], [5, 5, 0], [0, 10, 0], [0, 10, 0], [10, 0, 0], [0, 9, 1]]


def test_before_the_button_nothing_is_ever_only_on_the_new_system():
    for c in COPIED:
        for w in WRITTEN:
            old, both, new = standing(c, w)
            assert new == 0 and old + both == VOLUME_TB


def test_the_button_is_lit_only_when_nothing_is_only_on_the_old_one():
    for s in _act().values():
        button = next(k.text for k in s.looks if k.region_id == "button")
        if button == "lit":
            assert ready(tuple(r.value for r in s.ledger.rows))
    assert [ready(standing(c, 0)) for c in COPIED].count(True) == 1


def test_after_the_button_what_is_the_same_on_both_only_shrinks():
    same = [standing(VOLUME_TB, w, pressed=True)[1] for w in WRITTEN]
    assert same == sorted(same, reverse=True) and same[0] > same[-1]


def test_passing_back_is_what_keeps_the_old_one_whole():
    assert standing(VOLUME_TB, 1, passed_back=False)[2] == 1 and standing(VOLUME_TB, 1)[2] == 0
    assert all("no way back" in c.headline for c in WHAT_IF.cells if c.key.startswith("2-"))
