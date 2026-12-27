"""TI-005: what 4:2:2 costs on a few pixels."""

from __future__ import annotations

import ast
import pathlib

import pytest

from app import chroma
from app.engine import mode_table
from app.leveling import leveled


# Pinned from the code.
SUNSET_MAX = 1
RED_ON_BLUE = (145, 64)


def _strips():
    return {s.id: s for s in chroma.chroma_response().strips}


@pytest.mark.parametrize("level", range(256))
def test_any_grey_round_trips_within_one_code(level):
    grey = (level, level, level)
    assert chroma.measure([[grey, grey]])["max_error"] <= 1
    # ... also beside a different grey.
    other = (255 - level,) * 3
    assert chroma.measure([[grey, other]])["max_error"] <= 1


def test_a_pair_of_one_colour_round_trips_within_one_code():
    steps = range(0, 256, 15)
    row = [p for r in steps for g in steps for b in steps for p in ((r, g, b),) * 2]
    assert chroma.measure([row])["max_error"] <= 1


def test_alternating_red_and_blue_is_badly_wrong():
    assert chroma.measure([[chroma.RED, chroma.BLUE] * 8])["max_error"] > 64


def test_luma_moves_at_most_one_code_before_clipping():
    steps = (0, 1, 63, 128, 254, 255)
    colours = [(r, g, b) for r in steps for g in steps for b in steps]
    row = [p for a in colours for b in colours for p in (a, b)]
    assert chroma.measure([row])["luma_shift_unclipped"] <= 1
    for strip in _strips().values():
        assert strip.max_luma_shift_unclipped <= 1


def test_the_three_strips_as_computed():
    s = _strips()
    assert (s["black-on-white"].max_error, s["black-on-white"].changed_pixels) == (0, 0)
    assert s["sunset"].max_error == SUNSET_MAX
    assert s["sunset"].max_error <= 2
    assert (s["red-on-blue"].max_error, s["red-on-blue"].changed_pixels) == RED_ON_BLUE


def test_clipping_can_move_brightness_and_the_page_says_so():
    assert _strips()["red-on-blue"].max_luma_shift_clipped > 1
    assert "cut off" in chroma.CHROMA.method


def test_strips_are_whole_and_every_stroke_is_one_pixel_wide():
    for strip in _strips().values():
        n = strip.width * strip.height
        assert len(strip.source) == len(strip.received) == len(strip.error) == n
    ink = chroma.text_strip(chroma.RED, chroma.BLUE)
    # The vertical stem of the first L: ink with paper either side.
    assert [ink[3][x] for x in (9, 10, 11)] == [chroma.BLUE, chroma.RED, chroma.BLUE]


def test_pixel_densities_come_from_the_panel():
    r = chroma.CHROMA
    assert (r.luma_width, r.luma_height, r.chroma_width, r.chroma_height) == (3840, 2160, 1920, 2160)
    assert (r.luma_ppi, r.chroma_ppi_horizontal) == (163, 82)


def test_the_panel_does_not_claim_4_2_2_is_offered():
    for level in range(1, 6):
        text = leveled(chroma.CHROMA, level).offered.lower()
        assert "driver" in text or "graphics software" in text
        assert "not" in text


def test_the_table_row_the_panel_explains_is_still_there():
    assert "120-10-422" in {m.id for m in mode_table()}


def test_an_odd_row_is_refused():
    with pytest.raises(ValueError):
        chroma.round_trip_422([[chroma.RED]])


def test_the_module_is_pure():
    tree = ast.parse(pathlib.Path(chroma.__file__).read_text())
    named = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    named |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not named & {"fastapi", "time", "random", "os", "datetime", "asyncio", "pathlib"}
