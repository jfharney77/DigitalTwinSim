"""Live Optics' one idea: add the same moment on every server, and mind which moments were watched."""

from itertools import combinations

from app.engine import ACT_PHASE, DAY, DAY_MOST, END, added, looks_at, percentile, simulate, together, worst_hours
from app.facts import ALIGNED_95, MONTH_END, MORNING, ORDINARY, SUM_OF_PEAKS


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_quick_sum_is_the_total_on_every_step():
    assert all(s.ledger.total == SUM_OF_PEAKS == 4454 for s in simulate() if s.ledger)
    assert list(_rows().values()) == [[4454, 0, 0], [700, 0, 3754], [1219, 421, 2814], [2000, 0, 2454], [2000, 0, 2454]]


def test_the_curves_give_dells_two_figures_and_dells_73_percent():
    assert worst_hours(ORDINARY) == SUM_OF_PEAKS and DAY == ALIGNED_95
    assert round(100 * (1 - DAY / SUM_OF_PEAKS)) == 73


def test_the_added_curve_lies_between_the_largest_group_and_the_sum_of_all():
    for day in (ORDINARY, MONTH_END, together(ORDINARY)):
        assert max(max(c) for c in day.values()) <= max(added(day)) <= worst_hours(day)
    assert max(added(together(ORDINARY))) == worst_hours(ORDINARY)


def test_more_groups_never_bring_the_two_sums_closer():
    names = list(ORDINARY)
    gap = {g: worst_hours(d) - max(added(d)) for n in range(1, 7) for g in combinations(names, n) for d in [{k: ORDINARY[k] for k in g}]}
    assert all(gap[g] <= gap[tuple(n for n in names if n in (*g, extra))] for g in gap for extra in names if extra not in g)


def test_a_shorter_run_never_sees_more_than_the_longer_one_around_it():
    morning, day, week = looks_at([ORDINARY], MORNING), looks_at([ORDINARY]), looks_at([ORDINARY] * 6 + [MONTH_END])
    assert max(morning) <= max(day) <= max(week) == END


def test_one_look_in_twenty_is_72_minutes_of_a_day():
    seen = looks_at([ORDINARY])
    assert len(seen) == 720 and percentile(seen) == 1219 and DAY_MOST == 1640
    assert (len(seen) // 20) * 2 == 72


def test_no_group_is_busier_at_the_months_end_than_its_own_worst_hour():
    assert all(max(MONTH_END[g]) <= max(ORDINARY[g]) for g in ORDINARY)
