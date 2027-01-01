"""zDP's one idea: at the full number of pictures, half the gap is half the past."""

from app.engine import ACT_PHASE, fields, reach_hours, simulate, span
from app.facts import CALENDAR_H, GAP_MIN, LOCKED_FOR_H, MAX_PICTURES, PICTURES_PER_SQUARE, SHORTEST_GAP_MIN, SLOW_FAULT_H


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_fields_always_add_to_1024():
    assert all(s.ledger.total == MAX_PICTURES == 1024 for s in _act().values())
    for hours in range(0, 200, 7):
        assert sum(fields(hours, GAP_MIN)) == MAX_PICTURES


def test_the_story_in_numbers():
    assert [_rows(k) for k in _act()] == [[0, 0, 1024], [240, 48, 736], *[[976, 48, 0]] * 4]


def test_the_reach_is_the_number_times_the_gap():
    assert round(reach_hours(10, 1024), 1) == 170.7 and round(reach_hours(5, 1024), 1) == 85.3
    assert reach_hours(12, 240) == 48  # Dell's own example
    assert span(reach_hours(10, 1024)) == "7 days and 2 hours" and span(reach_hours(5, 1024)) == "3 days and 13 hours"


def test_half_the_gap_is_half_the_past_at_any_number():
    for keep in (240, 512, 1024):
        for gap in (10, 20, 30):
            assert reach_hours(gap / 2, keep) * 2 == reach_hours(gap, keep)


def test_the_friday_fault_is_out_of_reach_at_five_minutes_and_not_at_ten():
    assert reach_hours(SHORTEST_GAP_MIN, MAX_PICTURES) < SLOW_FAULT_H < reach_hours(GAP_MIN, MAX_PICTURES)


def test_a_locked_picture_is_never_the_oldest():
    # All locked ones are from the last two days, and the strip reaches back further than that.
    assert reach_hours(SHORTEST_GAP_MIN, MAX_PICTURES) > LOCKED_FOR_H


def test_the_drawing_counts_what_the_ledger_counts():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "strip").cells
        by = {t: sum(c.count for c in cells if c.tone == t) * PICTURES_PER_SQUARE for t in ("on", "second", "off")}
        assert [by["on"], by["second"], by["off"]] == [r.value for r in s.ledger.rows]
        assert sum(c.count for c in next(k for k in s.looks if k.region_id == "calendar").cells) == CALENDAR_H
