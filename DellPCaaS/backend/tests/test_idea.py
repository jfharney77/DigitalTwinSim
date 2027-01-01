"""The one idea: a laptop given back in time works longer in all, and the rent runs until it has arrived."""

from app.engine import ACT_PHASE, BOUGHT, RENTED, RENTED_FORGOTTEN, months, rent, simulate
from app.facts import CONTRACT, FACTS, LAPTOPS, LEAVE_AT, RENT, USED_AGAIN


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_rows_are_the_story():
    rows = [[r.value for r in s.ledger.rows] for s in _act().values()]
    assert rows == [[5400, 0, 0, 1800], [3600, 3456, 0, 144], [4800, 0, 0, 2400], [3360, 3686, 0, 154], [3600, 3341, 120, 139]]
    assert all(sum(r) == 7200 for r in rows)


def test_every_calendar_has_seventy_two_squares():
    for s in _act().values():
        for k in s.looks:
            if k.cells:
                assert sum(c.count for c in k.cells) == 72


def test_the_share_used_again_is_dells_and_has_its_page():
    assert USED_AGAIN == 96
    assert any(f.known == "dell" and "96%" in f.text and f.source for f in FACTS)


def test_rent_runs_until_the_laptop_has_arrived():
    assert rent(RENTED) == LAPTOPS * CONTRACT * RENT == 180_000
    assert rent(RENTED_FORGOTTEN) - rent(RENTED) == 10 * 12 * RENT == 6000


def test_without_a_second_owner_renting_wastes_more_than_buying():
    assert months(RENTED, 0)[2] > months(BOUGHT, 0)[2] == months(RENTED, 50)[2] > months(RENTED, USED_AGAIN)[2]


def test_the_early_return_comes_after_half_of_the_contract():
    assert LEAVE_AT > CONTRACT / 2
