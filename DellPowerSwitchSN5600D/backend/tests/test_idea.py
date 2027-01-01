"""The SN5600D's one idea: it has no supply that can fail, and it shares the bar's one big failure."""

from app.engine import ACT_PHASE, SPARES, WHAT_IF, bar_live, dark_on_cords, simulate
from app.facts import NEED_W, REST_W, SHELF_SUPPLIES, SHELF_SUPPLY_W, SWITCH_W, SWITCHES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_four_switches_need_the_same_watts_on_every_step():
    assert all(s.ledger.total == NEED_W == 3760 for s in _act().values())


def test_a_switch_never_draws_from_the_other_kind_of_supply():
    assert _rows("A supply of its own dies") == [3760, 0, 0]
    assert _rows("The second one dies too") == [2820, 0, 940]
    assert _rows("Two supplies die in the shelf") == [0, 3760, 0]
    assert _rows("The bar itself goes off") == [0, 0, 3760]
    assert all(min(r.value for r in s.ledger.rows[:2]) == 0 for s in _act().values())


def test_the_shelf_has_two_to_spare_and_the_third_failure_is_everybodys():
    assert SPARES == 2 and (SHELF_SUPPLIES - 2) * SHELF_SUPPLY_W >= NEED_W + REST_W > (SHELF_SUPPLIES - 3) * SHELF_SUPPLY_W
    assert [bar_live(SHELF_SUPPLIES - n) for n in range(5)] == [True, True, True, False, False]


def test_on_the_bar_it_is_all_or_none():
    for c in WHAT_IF.cells:
        own, bar, missing = (r.value for r in c.ledger.rows)
        if c.key.startswith("0-"):
            assert own == 0 and bar in (0, NEED_W)
        else:
            assert bar == 0 and missing % SWITCH_W == 0


def test_with_supplies_of_their_own_switches_fail_one_at_a_time():
    assert [dark_on_cords(left) for left in ([2, 2, 2, 2], [1, 1, 1, 1], [0, 2, 2, 2], [0, 0, 2, 2])] == [0, 0, 1, 2]


def test_when_the_bar_is_off_every_switch_on_it_is_dark_and_the_corded_ones_run():
    looks = {k.region_id: k.text for k in _act()["The bar itself goes off"].looks}
    assert [looks[f"barred-{i}"] for i in range(1, SWITCHES + 1)] == ["dark"] * SWITCHES
    assert [looks[f"corded-{i}"] for i in range(1, SWITCHES + 1)] == ["runs"] * SWITCHES
