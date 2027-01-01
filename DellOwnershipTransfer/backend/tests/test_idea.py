"""The transfer's one idea: a form adds no month, it opens the ones that are there."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, after_transfer, simulate, split
from app.facts import OTHER_COUNTRY_DAYS, SAME_COUNTRY_DAYS, SOLD_AFTER, TERM, months


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_has_the_numbers_of_the_spec():
    assert list(_rows().values()) == [[0, 36, 0], [12, 0, 24], [12.5, 23.5, 0], [12.5, 0, 23.5], [13.2, 22.8, 0]]


def test_the_figures_add_to_36_on_every_step():
    assert all(sum(r) == pytest.approx(TERM) for r in _rows().values())


def test_a_transfer_never_adds_a_month():
    for sold in range(0, 37, 3):
        before = split(sold, False)
        for days in (SAME_COUNTRY_DAYS, OTHER_COUNTRY_DAYS):
            assert after_transfer(sold, 0, days)[1] <= before[2]


def test_time_runs_whether_the_months_can_be_used_or_not():
    gone = [r[0] for r in _rows().values()]
    assert gone == sorted(gone)
    for days in (SAME_COUNTRY_DAYS, OTHER_COUNTRY_DAYS, None):
        waits = [after_transfer(SOLD_AFTER, w, days)[0] for w in range(0, 30)]
        assert waits == sorted(waits)


def test_with_an_unknown_first_owner_the_months_stay_idle_to_the_end():
    assert all(after_transfer(SOLD_AFTER, w, None)[1] == 0 for w in range(40))
    assert after_transfer(SOLD_AFTER, 24, None) == (36, 0, 0)


def test_the_two_transfers_take_half_a_month_and_three_weeks():
    assert (months(SAME_COUNTRY_DAYS), months(OTHER_COUNTRY_DAYS)) == (0.5, 0.7)


def test_the_strip_has_one_square_for_every_month():
    for s in simulate():
        for k in s.looks:
            if k.region_id == "month-strip":
                assert sum(c.count for c in k.cells) == TERM


def test_the_panel_has_a_case_where_the_form_comes_too_late():
    assert any("ran out before" in c.headline for c in WHAT_IF.cells)
