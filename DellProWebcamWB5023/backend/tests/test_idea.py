"""The WB5023's one idea: the first 1.33 times of zoom are free, and the rest is made up."""

from fractions import Fraction

from app.engine import ACT_PHASE, COLS, ROWS, cut, frame_cells, pixels, place, sensor_cells, simulate, split
from app.facts import CALL, FREE_ZOOM, PICTURE, PICTURE_4K, SQUARE

ZOOMS = [Fraction(n, 12) for n in range(12, 49)]


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_five_steps_read_as_the_spec_has_them():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act()] == [
        (2_073_600, 0), (2_073_600, 0), (2_073_600, 0), (921_600, 1_152_000), (230_400, 1_843_200)]


def test_lens_and_made_up_are_the_whole_frame_and_the_lens_never_gives_more():
    for z in ZOOMS:
        for frame in (CALL, PICTURE):
            real, made = split(z, frame)
            assert real + made == pixels(frame) and 0 <= made and real <= pixels(PICTURE) / z**2


def test_free_up_to_a_third_closer_and_not_a_hair_further():
    assert FREE_ZOOM == Fraction(4, 3) and cut(FREE_ZOOM) == CALL
    assert all((split(z)[1] == 0) == (z <= FREE_ZOOM) for z in ZOOMS)


def test_a_call_at_full_size_has_no_free_zoom():
    assert split(Fraction(1), PICTURE)[1] == 0
    assert all(split(z, PICTURE)[1] > 0 for z in ZOOMS[1:])
    assert split(Fraction(5, 4), PICTURE) == (2_359_296, 1_327_104)


def test_a_4k_camera_is_free_up_to_twice():
    assert split(Fraction(2), CALL, PICTURE_4K)[1] == 0 < split(Fraction(21, 10), CALL, PICTURE_4K)[1]


def test_the_cut_stays_inside_the_picture_and_cannot_move_without_zoom():
    for n in range(1, COLS + 1):
        for k in range(21):
            assert 0 <= place(n, COLS, Fraction(k, 20)) <= COLS - n
    assert {place(COLS, COLS, Fraction(k, 20)) for k in range(21)} == {0}


def test_the_squares_drawn_are_the_points_counted():
    assert COLS * SQUARE[0] == PICTURE[0] and ROWS * SQUARE[1] == PICTURE[1]
    for z in (Fraction(1), Fraction(5, 4), FREE_ZOOM, Fraction(2), Fraction(4)):
        yellow = sum(n for t, n in sensor_cells(z, Fraction(1, 2)) if t == "on")
        real = sum(n for t, n in frame_cells(z) if t == "on")
        assert yellow * pixels(SQUARE) == pixels(cut(z)) and real * pixels(SQUARE) == split(z)[0]
