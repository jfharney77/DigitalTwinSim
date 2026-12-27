"""Dell's PoE budget table and the arithmetic around it (app/budget.py).

The expected values here are typed in from the documents or worked by hand,
not read back from the module under test."""

from __future__ import annotations

import math

import pytest

from app import budget as b
from twinkit.poe import CLASSES
from twinkit.testing import assert_engine_is_pure


def test_module_is_pure():
    assert_engine_is_pure(b)


# --- constants read from Dell on 2026-12-18 -----------------------------------


def test_ports_and_dells_own_figures():
    assert (b.TYPE2_PORTS, b.TYPE3_PORTS, b.PORTS) == (24, 24, 48)
    assert (b.TYPE2_W, b.TYPE3_W) == (30, 60)
    assert b.OWN_DRAW_W == 326
    assert b.TOTAL_POE_BUDGET_W == 2_160
    assert b.MAX_DRAW_W == 2_486


def test_class_reservations_come_from_the_shared_poe_module():
    assert b.TYPE2_W == CLASSES[4].allocation_w
    assert b.TYPE3_W == CLASSES[6].allocation_w


def test_the_port_sum_is_dells_total_budget_and_the_maximum_draw_adds_up():
    assert b.port_sum_w() == 24 * 30 + 24 * 60 == 2_160 == b.TOTAL_POE_BUDGET_W
    assert b.TOTAL_POE_BUDGET_W + b.OWN_DRAW_W == b.MAX_DRAW_W


# --- the table, verbatim ------------------------------------------------------


@pytest.mark.parametrize(
    "internal, line, shelf, watts",
    [
        (1, "high", 0, 1_274),
        (2, "high", 0, 2_160),
        (1, "low", 0, 624),
        (2, "low", 0, 1_479),
        (2, "low", 1, 2_096),
        (1, "low", 3, 2_160),
        (2, "low", 2, 2_160),
    ],
)
def test_dells_table_is_held_verbatim(internal, line, shelf, watts):
    assert b.budget_w(internal, line, shelf) == watts


def test_no_supply_no_budget():
    assert b.budget_w(0, "low") == 0


def test_only_the_rows_read_today_say_so():
    read = {(r.internal, r.line, r.shelf_psus) for r in b.BUDGET_TABLE if r.provenance == b.READ}
    assert read == {(1, "low", 0), (2, "low", 0)}
    for r in b.BUDGET_TABLE:
        assert r.provenance in (b.READ, b.QUOTED)
        if r.provenance == b.QUOTED:
            assert "not re-read" in r.provenance and not r.turn_on


# --- every row is reproduced by a stated sum ----------------------------------


def test_single_supply_rows_are_output_less_the_switch():
    assert 1_600 - 326 == 1_274 == b.derive_w(1, "high")
    assert 950 - 326 == 624 == b.derive_w(1, "low")


def test_two_supply_low_line_row_needs_095_not_the_stated_09():
    assert 2 * 950 * 0.95 - 326 == pytest.approx(1_479)
    assert b.derive_w(2, "low") == pytest.approx(1_479)
    assert b.derive_w(2, "low", 0, b.STATED_FACTOR_TWO_INTERNAL) == pytest.approx(1_384)
    e = b.explain(2, "low")
    assert e.factor == 0.95 and e.stated_factor == 0.9
    assert e.stated_w == pytest.approx(1_384)
    assert "1,479 W" in e.text and "1,384 W" in e.text and "not the row Dell prints" in e.text


def test_the_n2224px_row_read_today_agrees_with_095():
    """An independent check on the factor: the smaller PoE model's rows."""
    assert 950 - b.N2224PX_OWN_DRAW_W == b.N2224PX_BUDGET_W[1] == 712
    assert 2 * 950 * 0.95 - b.N2224PX_OWN_DRAW_W == pytest.approx(b.N2224PX_BUDGET_W[2])
    assert 2 * 950 * 0.9 - b.N2224PX_OWN_DRAW_W != pytest.approx(b.N2224PX_BUDGET_W[2])


def test_two_supply_high_line_row_is_capped_by_the_ports():
    assert 2 * 1_600 * 0.9 - 326 == pytest.approx(2_554)
    e = b.explain(2, "high")
    assert e.uncapped_w > 2_160 and e.capped_w == 2_160 == e.stated_w
    assert "capped" in e.text


def test_shelf_rows_come_out_of_the_stated_085():
    assert 3 * 950 * 0.85 - 326 == pytest.approx(2_096.5)
    assert math.floor(b.derive_w(2, "low", 1)) == 2_096
    assert "2,096.5 W" in b.explain(2, "low", 1).text and "Dell prints 2,096 W" in b.explain(2, "low", 1).text
    for internal, shelf in ((1, 3), (2, 2)):
        e = b.explain(internal, "low", shelf)
        assert e.uncapped_w == pytest.approx(4 * 950 * 0.85 - 326) and e.capped_w == 2_160


def test_every_row_is_within_a_watt_of_its_sum():
    for r in b.BUDGET_TABLE:
        e = b.explain(r.internal, r.line, r.shelf_psus)
        assert abs(e.capped_w - r.dell_w) < 1, r
        assert e.text


# --- what a budget buys (the spec's table) ------------------------------------


def test_what_each_feed_buys():
    rows = {(r.internal, r.line): r for r in b.buys_rows()}
    one_low, two_low = rows[(1, "low")], rows[(2, "low")]
    one_high, two_high = rows[(1, "high")], rows[(2, "high")]
    assert (one_low.type3_alone, one_low.type2_alone) == (10, 20)
    assert (two_low.type3_alone, two_low.type2_alone, two_low.both_short_w) == (24, 24, 681)
    assert (one_high.type3_alone, one_high.type2_alone, one_high.both_short_w) == (21, 24, 886)
    assert (two_high.type3_alone, two_high.type2_alone, two_high.both_short_w) == (24, 24, 0)
    assert one_low.both_short_w == 2_160 - 624


def test_dells_printed_port_counts_are_carried_beside_the_round_sum():
    assert b.buys(1, "low").dell_turn_on == "19x30W or 9x60W ports"
    assert b.buys(2, "low").dell_turn_on == "32x30W and 7x60W ports at full power"
    assert b.buys(1, "high").dell_turn_on == ""


def test_a_guard_band_in_range_gives_dells_three_counts_and_zero_does_not():
    above, at_most = b.guard_band_range()
    assert (above, at_most) == (39, 54)
    for g in (above + 1, 45, at_most):
        assert b.max_ports(624, 30, 48, g) == 19
        assert b.max_ports(624, 60, 24, g) == 9
        assert b.max_ports(1_479 - 32 * 30, 60, 24, g) == 7
    assert b.max_ports(624, 30, 48) == 20 and b.max_ports(624, 60, 24) == 10
    assert b.max_ports(1_479 - 32 * 30, 60, 24) == 8
    assert b.max_ports(624, 60, 24, above) == 9 and b.max_ports(1_479 - 32 * 30, 60, 24, above) == 8


def test_lldp_fits_fifteen_access_points_on_one_low_line_supply():
    aps = [b.access_point(n) for n in range(25, 49)]
    assert len(b.allocate(aps, 624, "lldp").powered) == 15 == 624 // 40
    assert len(b.allocate(aps, 624, "class").powered) == 10


# --- allocation and shedding --------------------------------------------------


def _full():
    return [b.camera(n) for n in range(1, 25)] + [b.access_point(n) for n in range(25, 49)]


def test_allocation_never_reserves_more_than_the_budget():
    ports = _full()
    for budget in (0, 29, 30, 624, 1_274, 1_479, 2_096, 2_160, 5_000):
        for mode in b.MODES:
            a = b.allocate(ports, budget, mode)
            assert a.reserved_w <= budget
            assert len(a.powered) + len(a.denied) == 48
            assert a.reserved_w == sum(b.reserve_w(p, mode) for p in ports if p.number in a.powered)


def test_power_goes_by_priority_then_lowest_port():
    a = b.allocate(_full(), 624)
    assert a.powered == tuple(range(25, 35))
    a = b.allocate(_full(), 1_479)
    assert a.powered == (1, *range(25, 49))


def test_a_port_that_does_not_fit_is_skipped_and_a_smaller_one_tried():
    ports = [b.access_point(25), b.camera(1)]
    a = b.allocate(ports, 45)
    assert a.powered == (1,) and a.denied == (25,)


def test_shed_takes_the_lowest_priority_and_highest_port_first():
    ports = _full()
    out = b.shed(ports, tuple(range(1, 49)), 1_274)
    assert out == (*range(24, 0, -1), 48, 47, 46)
    assert sum(b.reserve_w(p, "class") for p in ports if p.number in out) == 900
    # 886 W had to go; ports are whole, so 900 W went and 14 W is unused.
    assert 2_160 - 1_274 == 886 and 2_160 - 900 == 1_260 <= 1_274


def test_shed_takes_no_more_than_it_must_and_nothing_when_nothing_must_go():
    ports = _full()
    assert b.shed(ports, tuple(range(1, 49)), 2_160) == ()
    assert b.shed(ports, tuple(range(1, 49)), 2_159) == (24,)
    assert b.shed(ports, tuple(range(1, 49)), 1_440, "lldp") == ()
    assert b.shed(ports, tuple(range(1, 49)), 1_274, "lldp") == tuple(range(24, 15, -1))
    # No port that was shed would still fit beside the ones kept.
    for budget in (624, 1_274, 1_479):
        for mode in b.MODES:
            out = b.shed(ports, tuple(range(1, 49)), budget, mode)
            kept = [p for p in ports if p.number not in out]
            spare = budget - sum(b.reserve_w(p, mode) for p in kept)
            assert spare >= 0
            assert all(b.reserve_w(p, mode) > spare for p in ports if p.number in out)


def test_a_small_low_priority_port_keeps_power_a_larger_one_gives_up():
    ports = _full()
    out = b.shed(ports, tuple(range(1, 49)), 624, "lldp")
    # 15 access points at 40 W leave 24 W: one camera at 20 W stays on.
    assert 1 not in out and len(out) == 48 - 16


def test_shedding_and_allocating_afresh_agree():
    ports = _full()
    for budget in (624, 1_274, 1_479):
        for mode in b.MODES:
            kept = set(range(1, 49)) - set(b.shed(ports, tuple(range(1, 49)), budget, mode))
            assert kept == set(b.allocate(ports, budget, mode).powered), (budget, mode)


def test_a_sixty_watt_device_cannot_go_on_a_thirty_watt_port():
    with pytest.raises(AssertionError):
        b.access_point(3)
    assert b.port_type(24) == 2 and b.port_type(25) == 3


def test_the_price_is_carried_as_quoted():
    assert b.QUOTED_PRICE_CAD == 7_959.00 and b.QUOTED_PRICE_DATE == "2026-12-17"
