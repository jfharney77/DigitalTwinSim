"""The U3226Q's one idea: every screen gets checked, because nobody has to do it."""

from app.engine import ACT_PHASE, by_hand, by_themselves, corrected, drifted, simulate
from app.facts import EXPRESS_MIN, MOST_TRIES, SCREENS, SESSION_MIN, WARM_UP_MIN


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_steps_read_as_the_spec_has_them():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act()] == [(0, 0, 12), (3, 1, 8), (10, 2, 0), (12, 0, 0), (11, 0, 1), (11, 0, 1)]


def test_every_screen_is_in_exactly_one_row():
    for n in range(1, 40):
        for k in range(12):
            assert sum(by_hand(n, k)) == n == sum(by_themselves(n, k)) and min(*by_hand(n, k), *by_themselves(n, k)) >= 0


def test_a_screen_is_put_right_within_three_tries_or_stays_off():
    found = by_themselves(SCREENS)
    assert [corrected(found, t)[1] for t in (1, MOST_TRIES, MOST_TRIES + 1)] == [0, 0, found[1]]
    assert corrected(found, MOST_TRIES + 1) == found


def test_a_session_that_corrects_is_never_shorter_than_26_minutes():
    assert SESSION_MIN == WARM_UP_MIN + EXPRESS_MIN == 26


def test_an_upright_screen_is_never_counted_as_checked():
    assert all(by_themselves(SCREENS, u)[2] == u for u in range(SCREENS + 1))


def test_by_hand_and_by_night_find_the_same_screens_off():
    assert by_hand(SCREENS, SCREENS) == by_themselves(SCREENS) and len(drifted(SCREENS)) == 2


def test_the_desks_drawn_are_the_screens_counted():
    for s in _act():
        cells = next(k for k in s.looks if k.region_id == "studio").cells
        assert tuple(sum(c.count for c in cells if c.tone == t) for t in ("good", "warn", "off")) == tuple(r.value for r in s.ledger.rows)
