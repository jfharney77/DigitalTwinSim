"""The DD9410's one idea: a second controller turns a lost night into ten minutes, for jobs that can wait."""

from app.engine import ACT_PHASE, WHAT_IF, confirmed_after, goes_on, night, simulate
from app.facts import NIGHT_MIN, PATIENCE_MIN, TAKEOVER_MIN


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_five_nights():
    assert [_rows(k) for k in _act()] == [[480, 0, 0], [120, 0, 360], [480, 0, 0], [470, 10, 0], [120, 10, 350]]
    assert all(s.ledger.total == NIGHT_MIN for s in _act().values())


def test_every_minute_of_a_night_is_counted_once():
    for pair in (False, True):
        for at in range(0, NIGHT_MIN + 1, 5):
            for survives in (False, True):
                parts = night(pair, at, survives)
                assert sum(parts) == NIGHT_MIN and min(parts) >= 0


def test_a_good_night_is_the_same_with_one_controller_and_with_two():
    assert night(False, None) == night(True, None)


def test_no_confirmed_write_is_missing_after_the_takeover():
    confirmed = list(range(100))
    assert confirmed_after(confirmed, on_shelves=confirmed[:90], in_partner=confirmed[90:]) == confirmed
    assert confirmed_after(confirmed, on_shelves=confirmed[:90], in_partner=[]) != confirmed


def test_only_one_controller_ever_works():
    for s in _act().values():
        tones = {k.region_id: k.tone for k in s.looks}
        assert [tones["first"], tones["second"]].count("on") <= 1


def test_a_job_goes_on_only_if_it_can_wait_long_enough():
    assert goes_on(True, PATIENCE_MIN, TAKEOVER_MIN)
    assert not goes_on(False, PATIENCE_MIN, TAKEOVER_MIN) and not goes_on(True, 5, TAKEOVER_MIN)
    assert goes_on(True, 15, 10) and not goes_on(True, 15, 20)


def test_without_a_second_controller_the_program_makes_no_difference():
    for hour in range(4):
        assert len({c.headline for c in WHAT_IF.cells if c.key.startswith(f"0-{hour}-")}) == 1


def test_the_strip_shows_the_same_minutes_as_the_ledger():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "night").cells
        assert sum(c.count for c in cells) * 10 == NIGHT_MIN
        assert [sum(c.count for c in cells if c.tone == t) * 10 for t in ("good", "warn", "off")] == [r.value for r in s.ledger.rows]
