"""The warm-hours book's one idea: every hour was allowed, and the year was not."""

from app.engine import ACT_PHASE, HOT_HOURS, WARM_HOURS, add, counted, message, simulate, squares
from app.facts import HEAT_WAVE, HOT_LINE, JULY, JUNE, SEPTEMBER, WARM_LINE, YEAR_HOURS


def _rows():
    return [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]


def test_a_year_is_the_total_on_every_step():
    assert all(s.ledger.total == YEAR_HOURS == 8760 for s in simulate() if s.phase == ACT_PHASE)
    assert _rows() == [[8760, 0, 0], [8260, 500, 0], [8059, 701, 0], [7980, 740, 40], [7884, 805, 71], [8384, 305, 71]]


def test_the_lines_are_the_limits_and_the_margin():
    assert (WARM_LINE, HOT_LINE) == (42, 47) and WARM_HOURS == 876 and round(HOT_HOURS) == 88


def test_a_hot_hour_counts_for_both():
    assert counted(0, 1) == (1, 1) and counted(5, 2) == (7, 2)


def test_the_warning_comes_at_eight_tenths_and_before_the_critical_event():
    assert message(700, WARM_HOURS) == "quiet" and message(701, WARM_HOURS) == "warning" and message(875, WARM_HOURS) == "warning" and message(876, WARM_HOURS) == "critical"
    assert message(70, HOT_HOURS) == "quiet" and message(71, HOT_HOURS) == "warning" and message(88, HOT_HOURS) == "critical"


def test_the_story_reaches_the_allowance_exactly_and_an_old_june_leaves_it():
    assert counted(*add(JUNE, JULY, HEAT_WAVE, SEPTEMBER)) == (876, 71)
    assert counted(*add(JULY, HEAT_WAVE, SEPTEMBER)) == (376, 71)


def test_the_drawn_year_always_has_365_squares():
    for warm in range(0, 877, 73):
        for hot in range(0, 121, 10):
            assert sum(n for _, n in squares(warm, hot)) == 365
