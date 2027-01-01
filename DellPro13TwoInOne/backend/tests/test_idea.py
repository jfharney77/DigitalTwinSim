"""The folding laptop's one idea: its memory is a forecast made on the first day."""

from app.engine import ACT_PHASE, needs, short_from, simulate, split
from app.facts import LAPTOP_PRICE, NEED, SIZES, TALLY, YEARS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_tally_is_32_gb_on_every_step():
    assert all(s.ledger.total == TALLY == 32 for s in _act().values())


def test_the_trace_is_the_spec_s_table():
    assert _rows("Year 1, and plenty to spare") == [12, 0, 4, 16]
    assert _rows("Year 3, and just enough") == [16, 0, 0, 16]
    assert _rows("Year 4, and four are missing") == [16, 4, 0, 12]
    assert _rows("The case is open, and there is nothing to add") == [16, 8, 0, 8]
    assert _rows("The same year, ordered with 32") == [24, 0, 8, 0]


def test_no_more_is_in_memory_than_was_bought():
    for bought in SIZES:
        for need in range(1, 65):
            parts = split(need, bought, 64)
            assert parts[0] + parts[2] == bought and min(parts) >= 0 and sum(parts) == 64


def test_opening_the_case_changes_no_memory():
    grids = {label: next(k.cells for k in s.looks if k.region_id == "memory") for label, s in _act().items()}
    unbought = {label: sum(c.count for c in cells if c.tone == "off") for label, cells in grids.items()}
    assert [unbought[k] for k in list(unbought)[:-1]] == [16, 16, 16, 16], "the 16 GB laptop never gains any"
    assert list(unbought.values())[-1] == 0


def test_sixteen_run_short_in_year_four_and_thirty_two_never_do():
    assert short_from(16, NEED) == 4 and short_from(32, NEED) is None
    assert short_from(16, needs(12, "market")) == 4, "also at the market's 12% a year"
    assert short_from(16, needs(12, "none")) is None
    assert needs(12, "story") == {y: float(NEED[y]) for y in YEARS}


def test_the_break_even_chance_is_about_one_in_four():
    assert round(100 * SIZES[32] / LAPTOP_PRICE, 1) == 23.5
    assert SIZES[32] * 40 == 21_600 and 9 < SIZES[32] * 40 / LAPTOP_PRICE < 10
