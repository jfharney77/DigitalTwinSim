"""The KB813's one idea: the badge is needed at the door, so the PC locks, once Windows has been told to."""

from app.engine import ACT_PHASE, ALL, LOCK, NOTHING, SIGN_OFF, day, minutes, simulate
from app.facts import AWAY_MIN, BY_HAND, DAY_MIN, OUTINGS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_is_the_same_480_minutes():
    assert all(s.ledger.total == DAY_MIN == 480 for s in _act().values())


def test_the_five_days_of_the_story():
    assert [_rows(k) for k in _act()] == [[390, 30, 60], [390, 30, 60], [390, 90, 0], [390, 80, 10], [330, 150, 0]]


def test_with_nothing_set_pulling_the_badge_never_matters():
    for name in ALL:
        assert day(NOTHING, taken=frozenset({name})) == day(NOTHING, taken=frozenset()) == day(NOTHING, taken=ALL)


def test_with_a_setting_the_pc_is_open_only_while_the_badge_is_in_the_slot():
    for rule in (LOCK, SIGN_OFF):
        for name, _, length in OUTINGS:
            assert minutes(day(rule, taken=ALL - {name}), "open") == length
        assert minutes(day(rule), "open") == 0


def test_an_outing_locked_by_hand_is_locked_under_any_setting():
    assert minutes(day(NOTHING, by_hand=BY_HAND), "locked") == 30 and minutes(day(NOTHING), "open") == AWAY_MIN == 90


def test_without_a_badge_the_owner_is_shut_out_too():
    squares = day(LOCK, shut_out=60)
    assert set(squares[:6]) == {"shut out"} and minutes(squares, "open") == 0 and minutes(squares, "desk") == 330


def test_the_strip_on_the_map_shows_the_same_day_as_the_ledger():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "day").cells
        assert sum(c.count for c in cells) * 10 == DAY_MIN
        assert sum(c.count for c in cells if c.tone == "warn") * 10 == s.ledger.rows[2].value
