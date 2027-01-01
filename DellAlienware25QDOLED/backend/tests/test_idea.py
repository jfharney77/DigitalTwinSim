"""One idea: the picture is pulled wide and the world is not."""

from math import isclose

from app.engine import ACT_PHASE, ALL, CLOSE_COLS, CLOSE_ROWS, SCREEN_COLS, SCREEN_ROWS, WHAT_IF, close_up, in_view, passing, screen, seen, simulate, strip, view, width
from app.facts import DOOR, SQUARE, SQUARE_H, SQUARE_W, TARGET_DOTS, WIDE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_wide_view_is_the_total_on_every_step():
    assert ALL == 106 and all(s.ledger.total == 106 for s in _act().values())


def test_the_views_follow_from_the_shapes():
    assert isclose(view(SQUARE), 90) and isclose(view(WIDE), 106.26, abs_tol=0.01)
    assert seen(3 / 2) == 97
    assert round(100 * SQUARE_W * SQUARE_H / (1920 * 1080)) == 59


def test_the_target_grows_by_a_third_only_when_stretched():
    assert isclose(width(SQUARE, True) / width(WIDE, False), 4 / 3)
    assert width(SQUARE, False) == width(WIDE, False) == TARGET_DOTS
    assert round(width(SQUARE, True)) == 80


def test_a_runner_covers_a_point_just_as_long():
    assert isclose(passing(SQUARE, True), passing(WIDE, False)) and isclose(passing(3 / 2, True), 0.2)


def test_nobody_beyond_45_degrees_is_drawn_in_the_square_shape():
    assert all(not in_view(SQUARE, a) for a in range(46, 180)) and all(in_view(SQUARE, a) for a in range(45))
    assert in_view(WIDE, DOOR) and not in_view(SQUARE, DOOR)
    for shape, stretched in ((SQUARE, True), (SQUARE, False)):
        assert "good" not in dict(screen(shape, stretched, True, False))
    assert "good" in dict(screen(WIDE, False, True, False))


def test_the_drawings_have_a_cell_for_everything():
    for shape in (WIDE, SQUARE):
        for flag in (False, True):
            assert sum(n for _, n in strip(shape, flag, not flag)) == ALL
            assert sum(n for _, n in screen(shape, flag, flag, not flag)) == SCREEN_COLS * SCREEN_ROWS
            assert sum(n for _, n in close_up(shape, flag)) == CLOSE_COLS * CLOSE_ROWS
    assert sum(n for t, n in strip(SQUARE, False, False) if t == "off") == 16


def test_the_door_is_empty_with_the_button_and_not_without():
    looks = lambda label: {k.region_id: k.text for k in _act()[label].looks}
    assert looks("An opponent at the door")["door"] == "not drawn"
    assert looks("The same door in the wide picture")["door"] == "in view"


def test_the_panel_loses_the_door_only_in_the_square_shape():
    cells = {c.key: c.headline for c in WHAT_IF.cells}
    assert "not drawn" in cells["2-1-4"] and "is on the screen" in cells["0-1-4"] and "is on the screen" in cells["1-1-4"]
