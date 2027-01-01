"""The foreign card's one idea: the fans howl because the server knows nothing, and silence teaches it nothing."""

from app.engine import ACT_PHASE, FOREIGN, NEEDS, plan, short_by, simulate
from app.facts import BUSY_NEED, FULL, KNOWN_NEEDS, LISTED_NEED

SETTINGS = ("auto", "off", 20, 40, 60, 80)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_three_figures_are_all_the_fans_can_give():
    assert all(s.ledger.total == FULL == 100 for s in _act().values())
    assert all(sum(plan(c, s)) == FULL and min(plan(c, s)) >= 0 for c in NEEDS for s in SETTINGS)


def test_known_cards_never_cause_suspicion():
    assert all(plan(c, s)[1] == 0 for c in ("none", "listed") for s in SETTINGS)
    assert _rows("A stranger, and the fans howl") == [12, 88, 0]


def test_no_setting_lowers_what_a_known_card_asks_for():
    assert all(plan("listed", s)[0] == LISTED_NEED for s in SETTINGS)
    assert all(plan(c, s)[0] >= max(KNOWN_NEEDS) for c in NEEDS for s in SETTINGS)


def test_the_servers_figures_are_the_same_whether_the_stranger_works_or_not():
    assert _rows("Somebody switches the guess off") == _rows("The stranger gets to work") == [12, 0, 88]
    assert all(plan("idle", s) == plan("busy", s) for s in SETTINGS)
    assert (short_by("idle", "off"), short_by("busy", "off")) == (0, 48)


def test_the_question_mark_outlives_every_setting():
    for s in _act().values():
        looks = {k.region_id: k.text for k in s.looks}
        if looks["slot-4"].startswith("foreign"):
            assert looks["tag-4"] == "?" and not any(n.source == "slot-4" for n in s.lines)


def test_the_least_safe_number_is_the_cards_own_need():
    assert min(n for n in range(FULL + 1) if short_by("busy", n) == 0) == BUSY_NEED
    assert all(short_by(c, "auto") == 0 for c in FOREIGN)
