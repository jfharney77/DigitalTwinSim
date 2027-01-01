"""The retainer's one idea: help is ready on the bad day, and luck lets the hours lapse."""

from app.engine import ACT_PHASE, WHAT_IF, charged, first_helper, simulate, split
from app.facts import ADVICE_H, ATTACK_WORK_H, BLOCK_H, BOUGHT, HOURS_ON_SALE, RETURN_WORK_H, TERM_MONTHS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_year_in_hours():
    assert [[int(r.value) for r in s.ledger.rows] for s in _act()] == [
        [0, 0, 120, 0], [48, 0, 72, 0], [56, 0, 64, 0], [56, 40, 24, 0], [56, 40, 0, 24]]


def test_work_from_afar_is_counted_in_whole_blocks_and_never_too_low():
    for w in range(0, 301):
        assert charged(w) % BLOCK_H == 0 and w <= charged(w) < w + BLOCK_H
    assert charged(ATTACK_WORK_H) == 48 and charged(RETURN_WORK_H) == 8


def test_nothing_lapses_before_the_year_ends_and_nothing_is_left_after_it():
    for bought in HOURS_ON_SALE:
        for month in range(1, 16):
            attack, advised, there, lapsed, beyond = split(bought, (ATTACK_WORK_H,), ADVICE_H, month)
            assert attack + advised + there + lapsed == bought and beyond == max(0, 48 - bought)
            assert (lapsed == 0) if month <= TERM_MONTHS else (there == 0)


def test_the_first_week_never_touches_the_glass():
    assert _act()[0].ledger.rows[2].value == BOUGHT == 120


def test_the_first_helper_comes_after_two_and_six_hours():
    assert first_helper() == 8


def test_a_quiet_year_that_nobody_watches_loses_everything():
    cells = {c.key: c for c in WHAT_IF.cells}
    for i, bought in enumerate(HOURS_ON_SALE):
        assert cells[f"{i}-0-0"].ledger.rows[3].value == bought
        assert cells[f"{i}-0-2"].ledger.rows[3].value == 0
