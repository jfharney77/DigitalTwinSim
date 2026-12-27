"""The R7525's one idea: a processor link and device lanes are the same lanes."""

import pytest

from app.engine import ACT_PHASE, ALL_LANES, device_lanes, link_lanes, simulate
from app.machine import LANES_PER_CARD, LANES_PER_CPU


def _act():
    return {s.label: s.ledger for s in simulate() if s.phase == ACT_PHASE}


def test_the_total_never_moves():
    assert {b.total for b in _act().values()} == {ALL_LANES} == {256}


@pytest.mark.parametrize("links, lanes", [(4, 128), (3, 160)])
def test_amds_arithmetic(links, lanes):
    assert device_lanes(links) == lanes == ALL_LANES - link_lanes(links)


def test_four_links_leave_no_more_than_one_processor_offers():
    assert device_lanes(4) == LANES_PER_CPU


def test_one_link_moves_exactly_thirty_two_lanes_to_free():
    before, after = _act()["The drives take most of the rest"], _act()["One link becomes 32 lanes"]
    assert before.rows[0].value - after.rows[0].value == 32 == after.rows[-1].value - before.rows[-1].value


def test_the_fourth_card_needs_the_trade():
    free_with_four = _act()["The drives take most of the rest"].rows[-1].value
    assert free_with_four < 4 * LANES_PER_CARD == _act()["Four cards instead of two"].rows[2].value
    assert _act()["Four cards instead of two"].rows[-1].value == 0
