"""The X560's one idea: the same disks hold more in three buildings than in two."""

import pytest

from app.engine import ACT_PHASE, SQUARES, short_after_a_fire, simulate, split, squares
from app.facts import DELL_OVERHEAD, FEWEST_NODES, NODES, RAW_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_plan_spends_the_same_2304_tb():
    assert all(s.ledger.total == RAW_TB == 2_304 for s in _act().values())


def test_the_plans_read_as_the_arithmetic_says():
    assert [_rows(label) for label in _act()] == [[1728, 576, 0, 0], [864, 288, 1152, 0], [1152, 384, 768, 0], [1296, 432, 576, 0], [972, 324, 432, 576]]


@pytest.mark.parametrize("sites", range(1, 9))
def test_raw_over_data_is_dells_table(sites):
    assert RAW_TB / split(sites)[0] == pytest.approx(DELL_OVERHEAD[sites], abs=0.01)


@pytest.mark.parametrize("sites", range(2, 9))
def test_what_is_kept_for_others_is_one_share_of_the_rest(sites):
    data, inside, between, _ = split(sites)
    assert between == pytest.approx((data + inside) / (sites - 1))


def test_no_plan_puts_fewer_than_five_nodes_in_a_building():
    assert all(NODES // n >= FEWEST_NODES for n in (1, 2, 3, 4)) and NODES // 5 < FEWEST_NODES


def test_whole_copies_or_writing_in_one_place_undo_the_gain():
    two = split(2)[0]
    assert split(3)[0] > two > split(3, mixed=False)[0] == split(3, even=False)[0] == 576


def test_after_the_fire_864_tb_are_missing():
    assert short_after_a_fire(4) == pytest.approx(864)


def test_the_squares_fill_each_buildings_share():
    for n in (1, 2, 3, 4):
        assert sum(c for _, c in squares(*split(n)[:3], n)) == SQUARES // n
