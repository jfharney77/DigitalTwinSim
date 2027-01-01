"""The SE2726HGS's one idea: a point that turns slower than the pictures come is never finished."""

from app.engine import ACT_PHASE, picture_ms, reached, simulate, turning_ms
from app.facts import EXTREME_BEST_MS, EXTREME_MS, FAST_MS, HZ, SECOND_MS, SUPER_FAST_MS

RATES = (48, 60, 100, 120, 144, 200, 240)
TIMES = (FAST_MS, SUPER_FAST_MS, EXTREME_MS, EXTREME_BEST_MS)


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_a_second_has_a_thousand_milliseconds_on_every_step():
    assert all(s.ledger.total == SECOND_MS == 1000 for s in _act())
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[300, 700], [1000, 0], [720, 280], [240, 760], [120, 880]]


def test_nothing_is_settled_as_soon_as_the_turn_takes_longer_than_the_picture():
    for hz in RATES:
        for ms in TIMES:
            rests = SECOND_MS - turning_ms(hz, ms) > 1e-9
            assert rests == (ms < picture_ms(hz) - 1e-9), (hz, ms)


def test_fast_is_the_only_setting_that_fails_at_240():
    assert [ms for ms in TIMES if ms > picture_ms(HZ)] == [FAST_MS]
    assert round(reached(HZ, FAST_MS), 2) == 0.83


def test_a_lower_rate_always_leaves_more_rest():
    for ms in TIMES:
        rest = [SECOND_MS - turning_ms(hz, ms) for hz in RATES]
        assert all(a >= b - 1e-9 for a, b in zip(rest, rest[1:]))


def test_a_still_picture_is_settled_at_every_setting():
    assert all(turning_ms(hz, ms, 0) == 0 for hz in RATES for ms in TIMES)
