"""The P2425E's one idea: menus take their share once, so all the extra lines go to the work."""

from app.anatomy import ANATOMY, STRIPE
from app.engine import ACT_PHASE, call, film, menus, rows, sheet_lines, simulate, table
from app.facts import DOT_MM, FILM_LINES, GLASS_MM, LINES, ROW_LINES, SISTER_GLASS_MM, SISTER_LINES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_1200_lines():
    assert all(s.ledger.total == LINES == 1200 for s in _act().values())


def test_menus_take_the_same_on_both_screens_at_every_size():
    for size in (100, 110, 125, 150):
        assert table(LINES, size)[0] == table(SISTER_LINES, size)[0] == menus(size)


def test_all_the_extra_lines_go_to_the_table():
    assert table(LINES)[1] - table(SISTER_LINES)[1] == LINES - SISTER_LINES == 120
    assert _rows("The same table on the taller one") == [240, 960, 0]
    assert (rows(LINES), rows(SISTER_LINES)) == (48, 42)
    assert round(48 / 42 - 1, 3) == 0.143 > round(LINES / SISTER_LINES - 1, 3) == 0.111


def test_a_film_is_never_larger_on_the_taller_screen():
    assert film()[1] == call()[1] == FILM_LINES == SISTER_LINES
    assert film()[2] == call()[0] == 120


def test_rows_are_never_rounded_up():
    for size in range(100, 176, 5):
        assert rows(LINES, size) * ROW_LINES * size / 100 <= LINES - 240 * size / 100


def test_larger_letters_use_the_gain_up_at_110_percent():
    assert rows(LINES, 105) > rows(SISTER_LINES) == rows(LINES, 110) > rows(LINES, 125) == 36


def test_a_sheet_of_a4_fits_one_glass_and_not_the_other():
    assert sheet_lines() == 1100 and SISTER_GLASS_MM < 297 < GLASS_MM == LINES * DOT_MM


def test_the_map_draws_heights_to_one_scale():
    by = {r.id: r for r in ANATOMY.regions}
    assert abs((by["tall-glass"].h - by["flat-glass"].h) - 6 * STRIPE) < 1e-6
    assert abs(by["sheet"].h - sheet_lines() / ROW_LINES * STRIPE) < 1e-6
