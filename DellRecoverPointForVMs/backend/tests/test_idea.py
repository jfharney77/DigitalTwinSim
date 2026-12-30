"""RecoverPoint for VMs' one idea: any minute in the journal, and a journal measured in gigabytes."""

import pytest

from app.engine import (ACT_PHASE, MISTAKE, OPENED, WANTED, WEEK, can_go_to, clock, history_room, oldest_moment, simulate, written_since)
from app.facts import HEAVY_DAY_GB, JOURNAL_GB, NORMAL_DAY_GB

ROOM = history_room(JOURNAL_GB)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _days(label):
    return {x.label: x.value for x in _act()[label].readouts}["days you can go back"]


def test_the_ledger_and_the_days_of_the_five_steps():
    assert [_rows(k) for k in _act()] == [[0, 20, 80], [40, 20, 40], [80, 20, 0], [80, 20, 0], [80, 20, 0]]
    assert [_days(k) for k in _act()] == ["0", "2", "4", "4", "1"]


def test_the_history_kept_is_exactly_what_fits():
    for now in (4, OPENED, 5.5, 6):
        assert written_since(WEEK, oldest_moment(WEEK, now, ROOM), now) == pytest.approx(ROOM)


def test_the_minute_before_is_there_on_friday_and_gone_on_saturday_night():
    assert clock(WANTED) == "Friday 14:31" and clock(MISTAKE) == "Friday 14:32"
    assert can_go_to(WEEK, WANTED, OPENED, ROOM)
    assert not can_go_to(WEEK, WANTED, 6, ROOM)
    assert clock(oldest_moment(WEEK, 6, ROOM)) == "Saturday 00:00"


def test_nothing_outside_the_journal_can_be_picked():
    now = 5.0
    oldest = oldest_moment(WEEK, now, ROOM)
    assert can_go_to(WEEK, oldest, now, ROOM) and can_go_to(WEEK, now, now, ROOM)
    assert not can_go_to(WEEK, oldest - 1 / 1440, now, ROOM) and not can_go_to(WEEK, now + 1 / 1440, now, ROOM)


def test_going_back_uses_no_history():
    assert _rows("Back to the minute before the mistake") == _rows("The journal is full, and that is normal")


def test_four_times_the_writes_leave_a_quarter_of_the_days():
    assert ROOM / NORMAL_DAY_GB == 4 and ROOM / HEAVY_DAY_GB == 1


def test_the_hospital_needs_125_gb_for_two_days_with_a_rebuild():
    days = [NORMAL_DAY_GB] * 30 + [HEAVY_DAY_GB]
    assert 31 - oldest_moment(days, 31, history_room(125)) == pytest.approx(2)
    assert history_room(125) / NORMAL_DAY_GB == 5 and 28 * NORMAL_DAY_GB == history_room(700)
