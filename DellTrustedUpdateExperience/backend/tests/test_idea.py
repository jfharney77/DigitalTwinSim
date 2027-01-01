"""The one idea: one date a month means one restart, and a finished repair that waits."""

from datetime import date, timedelta

from app.engine import ACT_PHASE, DAYS, WHAT_IF, next_date, simulate
from app.facts import CATALOG_AFTER, KNOWN, LONG_MONTH, PROGRAM_AFTER, READY, SHORT_MONTH


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _nth(year, month, weekday, n):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def test_every_step_accounts_for_the_same_31_days():
    assert DAYS == 31 and all(s.ledger.total == DAYS for s in _act().values())


def test_the_steps_in_order():
    assert _rows("A hole becomes known") == [10, 0, 0, 21]
    assert _rows("The repair is finished, and waits") == [10, 4, 0, 17]
    assert _rows("The second Tuesday comes") == [10, 18, 0, 3]
    assert _rows("Twelve parcels, one restart") == [10, 21, 0, 0]
    assert _rows("The same hole, judged dangerous") == [10, 4, 17, 0]


def test_the_story_has_real_dates():
    start, nxt = _nth(2027, 1, 1, 2), _nth(2027, 2, 1, 2)
    assert start == date(2027, 1, 12) and (nxt - start).days == SHORT_MONTH
    assert (_nth(2027, 2, 4, 2) - nxt).days == PROGRAM_AFTER and (_nth(2027, 2, 1, 4) - nxt).days == CATALOG_AFTER
    assert start + timedelta(days=KNOWN) == date(2027, 1, 22) and start + timedelta(days=READY) == date(2027, 1, 26)


def test_after_35_days_the_second_friday_comes_before_the_second_tuesday():
    months = [(y, m) for y in range(2020, 2050) for m in range(1, 13)]
    for (y0, m0), (y1, m1) in zip(months, months[1:]):
        gap = (_nth(y1, m1, 1, 2) - _nth(y0, m0, 1, 2)).days
        friday = (_nth(y1, m1, 4, 2) - _nth(y1, m1, 1, 2)).days
        assert gap in (SHORT_MONTH, LONG_MONTH) and friday in (3, -4)
        assert gap == SHORT_MONTH or friday == -4


def test_outside_the_side_door_nothing_leaves_before_a_date():
    for ready in range(0, 57):
        assert next_date(ready, (28, 56)) >= ready and next_date(ready, (28, 56)) in (28, 56)


def test_a_day_later_costs_four_weeks():
    open_days = {c.key: c.ledger.rows[1].value for c in WHAT_IF.cells}
    assert open_days["3-0-1"] == 7 and open_days["4-0-1"] == 34


def test_one_restart_for_the_date_and_one_for_the_emergency():
    count = {label: next(r.value for r in s.readouts if r.label == "restarts so far") for label, s in _act().items()}
    assert count["Twelve parcels, one restart"] == "1" and count["The same hole, judged dangerous"] == "2"
