"""The spec's sums (DCI-377), recomputed here from the listed figures.

Nothing in this file calls ``build_watts`` to get its expected values: each
total is written out as plain arithmetic on the watts Dell, NVIDIA and AMD
print, plus the twin's 140 W allowance, so a change to a part's figure or to
the allowance fails here before it reaches the page.
"""

from __future__ import annotations

import pytest

import app.budget as budget_module
from app.budget import (
    CARDS,
    MENU,
    PROCESSORS,
    REST_W,
    SUPPLIES,
    UNLISTED_DUAL_600,
    build_watts,
    cards_watts,
    fits,
    menu_check,
    rest_room,
    second_card_by_processor,
    smallest_supply,
    unlisted_check,
    why_rows,
)
from twinkit.testing import assert_engine_is_pure


def test_budget_module_is_pure():
    assert_engine_is_pure(budget_module)


def test_the_listed_figures_are_the_ones_read():
    assert {s.rating_w for s in SUPPLIES.values()} == {500, 750, 1500}
    assert [(p.name, p.cores, p.watts) for p in PROCESSORS.values()] == [
        ("Xeon 634", 12, 150), ("Xeon 636", 12, 170), ("Xeon 638", 16, 180),
        ("Xeon 654", 18, 200), ("Xeon 656", 20, 210), ("Xeon 658X", 24, 250),
    ]
    assert {c.id: c.watts for c in CARDS.values()} == {
        "rtx-a400": 50, "radeon-w7400": 55, "rtx-a1000": 50, "a800": 240,
        "rtx-pro-2000": 70, "rtx-pro-4000": 145, "rtx-pro-4500": 200,
        "rtx-pro-5000": 300, "rtx-pro-6000-max-q": 300, "rtx-pro-6000": 600,
    }
    assert REST_W == 140


def test_every_figure_names_the_page_it_was_read_on():
    for part in [*SUPPLIES.values(), *PROCESSORS.values(), *CARDS.values()]:
        assert part.source.startswith("https://"), part.id
    assert not any(c.estimated for c in CARDS.values())


def test_the_five_builds_of_the_spec():
    """1,590 / 990 / 990 / 825 / 340 W. The spec wrote 810 W for the triple,
    taking the RTX PRO 4000 at about 140 W; NVIDIA's page says 145 W."""
    assert build_watts("xeon-658x", ("rtx-pro-6000",) * 2) == 250 + 600 + 600 + 140 == 1590
    assert build_watts("xeon-658x", ("rtx-pro-6000-max-q",) * 2) == 250 + 300 + 300 + 140 == 990
    assert build_watts("xeon-658x", ("rtx-pro-6000",)) == 250 + 600 + 140 == 990
    assert build_watts("xeon-658x", ("rtx-pro-4000",) * 3) == 250 + 3 * 145 + 140 == 825
    assert build_watts("xeon-634", ("rtx-a400",)) == 150 + 50 + 140 == 340


def test_the_why_rows_carry_those_sums_and_verdicts():
    rows = {r.id: r for r in why_rows()}
    assert [r.total_watts for r in why_rows()] == [1590, 990, 990, 825, 340]
    two = rows["second-600"]
    assert (two.fits, two.over_watts, two.supply_watts, two.load_percent, two.listed) == (False, 90, 1500, 106, False)
    pair = rows["dual-max-q"]
    assert (pair.fits, pair.supply_watts, pair.load_percent, pair.headroom_watts) == (True, 1500, 66, 510)
    one = rows["one-600"]
    assert (one.supply_watts, one.load_percent, one.smaller_supply_watts, one.smaller_load_percent) == (1500, 66, 750, 132)
    assert one.fitted and sum(r.fitted for r in why_rows()) == 1
    triple = rows["triple-4000"]
    assert (triple.supply_watts, triple.load_percent, triple.smaller_load_percent) == (1500, 55, 110)
    entry = rows["entry"]
    assert (entry.supply_watts, entry.load_percent, entry.smaller_supply_watts) == (500, 68, None)
    for r in why_rows():
        assert r.total_watts == r.cpu_watts + r.gpu_watts + r.rest_watts
        assert r.headroom_watts == r.supply_watts - r.total_watts
        assert r.over_watts == max(0, -r.headroom_watts)
        assert r.fits == (r.over_watts == 0)
        assert r.rest_watts == REST_W


def test_fits_is_a_sum_compared_with_a_rating():
    assert fits(1500, "psu-1500") and not fits(1501, "psu-1500")
    assert fits(990, "psu-1500") and not fits(990, "psu-750")
    # A margin policy is one argument: at 60% of the rating 990 W is refused.
    assert not fits(990, "psu-1500", max_load=0.6)
    assert smallest_supply(340).rating_w == 500
    assert smallest_supply(501).rating_w == 750
    assert smallest_supply(1590) is None


def test_dell_lists_twenty_graphics_options():
    assert len(MENU) == 20 and len({o.id for o in MENU}) == 20
    assert all(o.listed for o in MENU)
    for o in MENU:
        assert set(o.cards) <= set(CARDS), o.id
    sizes = sorted(len(o.cards) for o in MENU)
    assert sizes.count(1) == 9 and sizes.count(3) == 2 and sizes.count(2) == 9


def test_no_listed_option_needs_more_than_the_largest_supply():
    """Spec acceptance: menu_check returns a supply for every listed option,
    with the 250 W processor and so with every smaller one."""
    for cpu in PROCESSORS:
        for row in menu_check(cpu):
            assert row.smallest_supply_watts in (500, 750, 1500), (cpu, row.id)
            assert row.total_watts <= 1500
    assert max(r.total_watts for r in menu_check()) == 990
    assert max(r.load_percent for r in menu_check() if r.smallest_supply_watts == 1500) == 66


def test_no_listed_option_holds_more_than_600_watts_of_cards():
    """The shape of the menu in one number: singles reach 600 W, and every
    pair and triple adds up to that or less."""
    assert max(cards_watts(o.cards) for o in MENU) == 600
    pairs = [o for o in MENU if len(o.cards) == 2 and len(set(o.cards)) == 1]
    assert max(CARDS[o.cards[0]].watts for o in pairs) == 300
    assert [o.id for o in MENU if "rtx-pro-6000" in o.cards] == ["pro-6000"]


def test_the_unlisted_pair_gets_no_supply_with_the_250_watt_processor():
    row = unlisted_check()
    assert not row.listed
    assert (row.card_watts, row.total_watts, row.smallest_supply_watts, row.load_percent) == (1200, 1590, None, None)
    assert UNLISTED_DUAL_600.id not in {o.id for o in MENU}


def test_the_unlisted_pair_fits_by_ten_watts_with_the_smallest_processor():
    """Where the spec's claim stops. With the 150 W Xeon 634 the sum is
    1,490 W: inside the rating, with no margin. The twin says so instead of
    claiming the supply rules the pair out for every processor."""
    row = unlisted_check()
    assert (row.total_low_watts, row.smallest_supply_low_watts) == (150 + 1200 + 140, 1500)
    rows = second_card_by_processor()
    assert [r.total_watts for r in rows] == [1490, 1510, 1520, 1540, 1550, 1590]
    assert [r.margin_watts for r in rows] == [10, -10, -20, -40, -50, -90]
    assert [r.fits for r in rows] == [True, False, False, False, False, False]
    # With a tenth of the rating kept back, no processor leaves room.
    assert all(not fits(r.total_watts, "psu-1500", max_load=0.9) for r in rows)


def test_the_result_without_the_estimate():
    """The allowance is this twin's; the bare sum is not. Two 600 W cards and
    the 250 W processor leave 50 W of the largest supply for everything
    else, so the verdict holds for any allowance above 50 W."""
    assert rest_room("xeon-658x", ("rtx-pro-6000",) * 2) == 1500 - 250 - 1200 == 50
    assert [r.rest_room_watts for r in second_card_by_processor()] == [150, 130, 120, 100, 90, 50]
    assert [r.bare_watts for r in second_card_by_processor()] == [1350, 1370, 1380, 1400, 1410, 1450]
    assert rest_room("xeon-658x", ("rtx-pro-6000-max-q",) * 2) == 650
    # The 750 W default and a 600 W card: nothing left with the smallest processor.
    assert rest_room("xeon-634", ("rtx-pro-6000",), "psu-750") == 0


@pytest.mark.parametrize("rating,count", [(500, 7), (750, 15), (1500, 20)])
def test_how_much_of_the_menu_each_supply_holds(rating, count):
    assert sum(1 for r in menu_check() if r.total_watts <= rating) == count


def test_a_bigger_processor_never_gets_a_smaller_supply():
    order = sorted(PROCESSORS.values(), key=lambda p: p.watts)
    for option in MENU:
        ratings = [smallest_supply(build_watts(p.id, option.cards)).rating_w for p in order]
        assert ratings == sorted(ratings), option.id


def test_the_750_watt_default_holds_no_600_watt_card_and_no_large_triple():
    by_id = {r.id: r for r in menu_check()}
    assert by_id["pro-6000"].smallest_supply_watts == 1500
    assert by_id["pro-6000"].smallest_supply_low_watts == 1500
    assert by_id["triple-pro-4000"].smallest_supply_watts == 1500
    assert by_id["triple-a1000"].smallest_supply_watts == 750
