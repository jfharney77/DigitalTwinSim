"""The Chromebook 11's one idea: the last day is fixed, so buying late buys less."""

from app.engine import ACT_PHASE, WHAT_IF, between, months, per_month, simulate
from app.facts import BOUGHT, DEALER, FACTS, LIFE, NEWER, OLDER


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_months_add_to_120_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[7, 0, 113], [19, 0, 101], [43, 0, 77], [7, 60, 53], [7, 113, 0]]
    assert all(s.ledger.total == LIFE == 120 for s in _act().values())


def test_the_last_day_never_moves():
    for model in (NEWER, OLDER):
        for year in range(2027, 2036):
            gone, used, left = months(model, (year, 1), (year, 1))
            assert used == 0 and left == between((year, 1), model.last) and gone + left == LIFE


def test_each_month_of_waiting_makes_the_rest_dearer():
    prices = [per_month(NEWER, (2027 + m // 12, m % 12 + 1)) for m in range(100)]
    assert all(a < b for a, b in zip(prices, prices[1:]))
    assert (round(per_month(NEWER, BOUGHT), 2), round(per_month(OLDER, BOUGHT), 2), round(per_month(NEWER, DEALER), 2)) == (4.34, 4.95, 6.36)


def test_the_dates_are_the_ones_on_the_page_that_is_cited():
    page = next(f for f in FACTS if "June 2036" in f.text)
    assert "June 2035 for the CC11260" in page.text and "support.google.com" in page.source.url
    assert NEWER.last == (2036, 6) and OLDER.last == (2035, 6)


def test_the_strips_show_the_ledger():
    for label, s in _act().items():
        strip = "older-years" if "next door" in label else "newer-years"
        cells = next(k for k in s.looks if k.region_id == strip).cells
        assert [c.count for c in cells] == [r.value for r in s.ledger.rows if r.value], label


def test_for_a_few_years_either_model_does():
    used = {c.key: c.ledger.rows[1].value for c in WHAT_IF.cells}
    assert used["0-0-0"] == used["1-0-0"] == 36
    assert used["0-0-6"] == 108 and used["1-0-6"] == 101, "nine years are too long for the older one only"
