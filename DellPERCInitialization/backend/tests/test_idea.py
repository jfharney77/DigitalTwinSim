"""The one idea: a fast initialization opens the array at once and leaves the same work to the first week."""

from app.engine import ACT_PHASE, WAYS_OPEN_AT_ONCE, WHAT_IF, agreed, plan, simulate, week
from app.facts import LOOK_AT_HOUR, RESTART_AFTER, STORY_GB, WEEK_HOURS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _tone(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_the_hours_add_to_one_week_on_every_step():
    assert all(s.ledger.total == WEEK_HOURS == 168 for s in _act().values())


def test_the_five_weeks():
    assert _rows("Shut until everything is done") == [100, 0, 68]
    assert _rows("The same, at the slow end") == [168, 0, 0]
    assert _rows("Open after a minute, finished on day seven") == [0, 150, 18]
    assert _rows("Give the worker more of the time") == [0, 45, 123]
    assert _rows("Shut for 40 hours, and then a restart") == [40, 128, 0]


def test_what_agrees_after_two_days():
    at = lambda way: round(100 * agreed(way, STORY_GB, LOOK_AT_HOUR))  # noqa: E731
    assert [at(w) for w in ("full", "slow", "fast", "raised", "cut short")] == [48, 24, 32, 100, 5]


def test_a_fast_start_never_shuts_the_door():
    for size in (300, 6000, 24000):
        assert all(plan(way, size)[0] == 0 for way in WAYS_OPEN_AT_ONCE)


def test_full_speed_comes_only_when_every_row_agrees():
    for s in _act().values():
        assert (_tone(s, "speed").text == "all of it") == (_tone(s, "array").text == "every row agrees")


def test_a_restart_costs_more_hours_than_either_way():
    assert sum(plan("cut short", STORY_GB)) == 190 > max(sum(plan("full", STORY_GB)), sum(plan("fast", STORY_GB)))
    # A full run that is over before the restart isn't touched by it.
    assert plan("cut short", RESTART_AFTER * 60) == plan("full", RESTART_AFTER * 60)


def test_the_calendar_is_the_ledger():
    for s in _act().values():
        assert sum(c.count for c in _tone(s, "week").cells) == WEEK_HOURS


def test_900_gb_is_the_largest_offered_size_that_fits_a_night():
    sizes = [int(o.replace(",", "").split()[0]) for o in WHAT_IF.knobs[1].options]
    assert max(n for n in sizes if week(*plan("full", n))[0] <= 16) == 900
