"""The long-life battery's one idea: nothing on the first day, and the working day in the third year."""

import pytest

from app.engine import ACT_PHASE, PACKS, SQUARES, WHAT_IF, _squares, day, gone, hours, simulate
from app.facts import CHARGES_A_YEAR, DAY_WH, FACTS, LONG_LIFE, ORDINARY, PACK_WH


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_new_pack_is_the_total_on_every_step():
    assert all(s.ledger.total == pytest.approx(PACK_WH) == 55.8 for s in _act().values())


def test_at_zero_charges_the_packs_are_equal_in_every_figure():
    assert day("ordinary", 0) == day("long", 0) == (40, 15.8, 0) and hours("ordinary", 0) == hours("long", 0) == 11.2


def test_the_steps_say_what_the_arithmetic_says():
    assert _rows("After a year") == pytest.approx([40, 7.6, 8.2])
    assert _rows("After two years") == pytest.approx([39.4, 0, 16.4])
    assert _rows("After three years, the ordinary pack") == pytest.approx([31.2, 0, 24.6])
    assert _rows("After three years, the long-life pack") == pytest.approx([40, 6.6, 9.2])
    assert [hours("ordinary", y * CHARGES_A_YEAR) for y in (1, 2, 3)] == [9.5, 7.9, 6.2] and hours("long", 3 * CHARGES_A_YEAR) == 9.3


def test_a_pack_has_its_rated_share_left_after_its_rated_charges():
    assert gone("ordinary", ORDINARY[0]) == pytest.approx(PACK_WH * 0.20) and gone("long", LONG_LIFE[0]) == pytest.approx(PACK_WH * 0.25)


def test_the_day_never_uses_more_than_it_needs():
    assert all(c.ledger.rows[0].value <= DAY_WH for c in WHAT_IF.cells)


def test_after_one_year_neither_pack_falls_short():
    for kind in PACKS:
        assert all(day(kind, n)[0] == DAY_WH for n in range(CHARGES_A_YEAR + 1))


def test_the_drawn_squares_are_one_pack():
    for kind in PACKS:
        for charges in range(0, 1001, 20):
            runs = _squares(kind, charges)
            assert sum(n for _, n in runs) == SQUARES and min(n for _, n in runs) >= 0
    assert dict(_squares("ordinary", 2 * CHARGES_A_YEAR))["warn"] == 1, "the one orange square of the second year"


def test_the_weak_facts_are_marked():
    said = " ".join(f.text for f in FACTS if f.known == "illustrative")
    assert "decline over the years" in said
    assert any("300" in f.text and "customer" in f.text for f in FACTS)
