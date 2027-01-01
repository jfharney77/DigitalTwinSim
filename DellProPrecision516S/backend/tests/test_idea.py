"""The 16S's one idea: 70 Wh with little hanging on it outlasts 96 Wh with a lot."""

import pytest

from app.engine import ACT_PHASE, LAPTOPS, WHAT_IF, left, scene_minutes, simulate, used, watts
from app.facts import AMD_MIN, BIG_MIN, BIG_WH, FACTS, SMALL_MIN, SMALL_SPEED, SMALL_WH


def _rows():
    return [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]


def test_used_and_left_add_to_70_and_the_sisters_to_96():
    assert _rows() == [[0, 70], [11.3, 58.7], [22.7, 47.3], [33.2, 36.8], [70, 0], [70, 0]]
    for t in range(0, SMALL_MIN + 60, 7):
        assert used(SMALL_WH, SMALL_MIN, t) + left(SMALL_WH, SMALL_MIN, t) == pytest.approx(70)
        assert used(BIG_WH, BIG_MIN, t) + left(BIG_WH, BIG_MIN, t) == pytest.approx(96)


def test_the_average_draw_times_the_hours_gives_the_battery_back():
    for wh, lasts, _ in LAPTOPS.values():
        assert watts(wh, lasts) * lasts / 60 == pytest.approx(wh)
    assert round(watts(SMALL_WH, SMALL_MIN), 2) == 2.83 and round(watts(BIG_WH, BIG_MIN), 2) == 8.19
    assert round(watts(BIG_WH, BIG_MIN) / watts(SMALL_WH, SMALL_MIN), 1) == 2.9
    assert round(watts(SMALL_WH, AMD_MIN), 2) == 4.64


def test_the_larger_battery_is_the_emptier_one_by_the_eighth_hour():
    assert left(BIG_WH, BIG_MIN, 240) > left(SMALL_WH, SMALL_MIN, 240)
    assert left(BIG_WH, BIG_MIN, 480) == 30.5 < left(SMALL_WH, SMALL_MIN, 480)


def test_the_scene_takes_27_minutes_against_10():
    assert scene_minutes(10, SMALL_SPEED) == 27


def test_the_whole_difference_is_never_given_to_the_graphics_card():
    stops = next(s for s in simulate() if s.label == "The small one stops too").description
    assert "15 hours 5 minutes" in stops and "AMD" in stops
    assert any("whole difference" in f.text and "can't" in f.text for f in FACTS)


def test_the_panel_turns_between_11_and_12_hours_for_the_sister():
    at = {c.key: c.tone for c in WHAT_IF.cells}
    assert at["2-2-0"] == "good" and at["2-3-0"] == "warn" and at["0-7-0"] == "good" and at["0-8-0"] == "warn"
