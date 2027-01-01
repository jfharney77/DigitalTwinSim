"""The one idea: the lens is bare in calls and at no other time, with nobody thinking of it."""

from itertools import product

from app.engine import ACT_PHASE, CELLS, day, minutes, simulate
from app.facts import DAY_MINUTES

COVERS = ("none", "slider", "careful", "safeshutter", "f9")


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_day_is_480_minutes_whatever_covers_the_lens():
    for cover, calls, program in product(COVERS, (0, 30, 90, 180, 240), (0, 5, 60)):
        cells = day(cover, calls, program)
        assert len(cells) == CELLS and sum(minutes(cells)) == DAY_MINUTES == 480


def test_the_five_days_of_the_story():
    assert _rows("A laptop with nothing over the lens") == [0, 90, 390]
    assert _rows("A slider, opened at ten and forgotten") == [120, 90, 270]
    assert _rows("SafeShutter, and the call is over") == [390, 90, 0]
    assert _rows("Another program wants the camera") == [385, 90, 5]
    assert _rows("F9 is pressed in the morning and forgotten") == [480, 0, 0]


def test_with_f9_pressed_no_program_opens_the_shutter():
    for calls, program in product((0, 90, 240), (0, 5, 60)):
        assert set(day("f9", calls, program)) <= {"covered", "black"}


def test_without_a_permitted_program_the_shutter_only_opens_for_calls():
    assert minutes(day("safeshutter", 0, 0)) == (480, 0, 0)
    assert day("safeshutter", 90, 0) == day("careful", 90, 0)


def test_the_light_is_on_whenever_the_camera_is_in_use():
    for label, light in {"A laptop with nothing over the lens": "off", "SafeShutter, and the call is over": "off", "Another program wants the camera": "on"}.items():
        assert next(k.text for k in _act()[label].looks if k.region_id == "light") == light


def test_the_story_marks_the_calls_that_f9_makes_black():
    assert day("f9").count("black") * 5 == 90
