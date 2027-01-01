"""The battery service's one idea: one replacement ends the cover, however long it was paid for."""

from app.engine import ACT_PHASE, age_at_the_end, can_buy, cells, months, replaced, simulate
from app.facts import EARLY, LATE, SPAN


def _rows():
    return [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]


def test_four_years_are_the_total_on_every_step():
    assert all(s.ledger.total == SPAN == 48 for s in simulate() if s.phase == ACT_PHASE)
    assert _rows() == [[12, 0, 36], [48, 0, 0], [21, 27, 0], [43, 5, 0], [48, 0, 0]]


def test_the_squares_on_the_map_say_what_the_ledger_says():
    for years in range(4):
        for worn in [None, *range(13, 49)]:
            run = dict(cells(years, worn))
            covered, over, unpaid = months(years, worn)
            assert sum(run.values()) == SPAN and run.get("warn", 0) == over and run["off"] == unpaid
            assert run["second"] + run["on"] + run.get("good", 0) == covered


def test_the_later_the_battery_is_worn_the_more_months_were_covered():
    covered = [months(3, m)[0] for m in range(13, 49)]
    assert covered == sorted(covered) and covered[0] < covered[-1]
    assert age_at_the_end(3, EARLY) == 30 and age_at_the_end(3, LATE) == 8


def test_nothing_is_replaced_outside_the_paid_time():
    assert not replaced(0, 18) and not replaced(1, 25) and replaced(1, 24) and not replaced(3, None)


def test_the_service_is_never_sold_after_the_first_year():
    assert can_buy(0) and can_buy(12) and not can_buy(13)


def test_never_more_than_one_ticket():
    for s in simulate():
        for k in s.looks:
            assert k.region_id != "ticket" or k.text in ("1 left", "torn off", "never used", "none")
