"""Auto On Time's one idea: it turns a computer on, and never off."""

from app.engine import ACT_PHASE, HOLIDAYS, HOURS, parts, simulate, week
from app.facts import CLOCK_HOUR, LESSONS_FROM, SCHOOL_DAYS

MODES = ("never-off", "hand", "weekdays", "every-day")


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_is_the_one_told():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[40, 128, 0], [40, 0, 128], [40, 5, 123], [32, 28, 108], [40, 53, 75], [32, 5, 131]]


def test_every_week_has_168_hours():
    assert all(sum(parts(week(m, h, r)[0])) == HOURS == 168 for m in MODES for h in HOLIDAYS.values() for r in (None, 1, 3))


def test_the_clock_starts_it_at_the_same_hour_on_every_weekday_holiday_or_not():
    for away in HOLIDAYS.values():
        hours = week("weekdays", away, 1)[0]
        assert all(hours[24 * d + CLOCK_HOUR] == "idle" and hours[24 * d + CLOCK_HOUR - 1] == "off" for d in range(SCHOOL_DAYS))


def test_once_started_it_runs_until_it_is_used():
    hours = week("weekdays", (0,))[0]
    assert set(hours[CLOCK_HOUR:24 + LESSONS_FROM]) == {"idle"} and len(hours[CLOCK_HOUR:24 + LESSONS_FROM]) == 25


def test_a_free_friday_costs_more_than_a_free_monday():
    friday, monday = parts(week("weekdays", (4,))[0])[1], parts(week("weekdays", (0,))[0])[1]
    assert friday > monday
    assert 24 - CLOCK_HOUR + 48 + LESSONS_FROM == 73


def test_nobody_waits_when_the_clock_is_set():
    assert week("weekdays")[1] == 0 and week("hand")[1] == 30
