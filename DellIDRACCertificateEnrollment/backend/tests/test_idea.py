"""Certificate enrollment's one idea: the servers renew themselves, and a closed office shows only when the reserve is over."""

from app.engine import ACT_PHASE, hours_by_hand, simulate, standing
from app.facts import ASK_LEFT_DAYS, CLOSED_DAYS, ENABLE_SECONDS, LIFE_DAYS, OLD_LIFE_DAYS, SERVERS, SETUP_SECONDS

LIVES, MARGINS, CLOSURES = (47, 100, 200, 398), (7, 14, 30), range(0, 400)


def _act():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_is_the_one_told():
    assert list(_act().values()) == [[1000, 0, 0], [0, 0, 1000], [1000, 0, 0], [394, 424, 182], [1000, 0, 0], [909, 91, 0]]


def test_every_server_is_counted_once():
    for life in LIVES:
        for left in MARGINS:
            for closed in CLOSURES:
                parts = standing(closed, life, left)
                assert sum(parts) == SERVERS and min(parts) >= 0


def test_an_open_office_leaves_none_overdue():
    assert all(standing(0, life, left) == (SERVERS, 0, 0) for life in LIVES for left in MARGINS)


def test_nothing_runs_out_before_the_reserve_is_over():
    for life in LIVES:
        for left in MARGINS:
            assert standing(left, life, left)[2] == 0 < standing(left + 1, life, left)[2]


def test_the_work_by_hand_grows_with_the_rounds():
    assert hours_by_hand(OLD_LIFE_DAYS) == 30 and hours_by_hand(LIFE_DAYS) == 8 * 30
    assert round((SERVERS * ENABLE_SECONDS + SETUP_SECONDS) / 3600) == 21
    assert round(SERVERS / (LIFE_DAYS - ASK_LEFT_DAYS)) == 30
    assert SERVERS - standing(CLOSED_DAYS)[0] == 606
