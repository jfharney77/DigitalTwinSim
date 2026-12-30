"""Peak Shift's one idea: plugged in and not drawing, and half empty at the end of the day."""

from app.engine import ACT_PHASE, WHAT_IF, charges_a_year, day, from_battery, level, saved_a_day, simulate, to_refill
from app.facts import BATTERY_WH, CHARGE_START, DAY_END, DAY_START, DEMAND_CHARGE, FLOOR, FLOOR_RANGE, LAPTOPS, LOAD_W, PEAK_END, PEAK_START


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(state, region):
    return next(k for k in state.looks if k.region_id == region)


def test_ninety_watt_hours_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 0, 90], [50, 0, 40], [50, 30, 10], [60, 30, 0], [60, 30, 0]]
    assert all(s.ledger.total == LOAD_W * (DAY_END - DAY_START) == 90 for s in _act())
    assert [_look(s, "battery").text for s in _act()] == ["100%", "100%", "50%", "50%", "100%"]


def test_the_wall_gives_nothing_in_the_window_while_the_battery_is_above_its_level():
    for tenth in range(0, 30):
        a, b = PEAK_START + tenth / 10, PEAK_START + (tenth + 1) / 10
        assert abs(day(b)[0] - day(a)[0]) < 1e-9 and level(b) < level(a)


def test_at_the_lowest_level_the_wall_takes_over():
    assert abs(level(PEAK_END, load=30) - FLOOR) < 1e-9
    assert day(PEAK_END, load=30)[0] > day(PEAK_START, load=30)[0]
    assert FLOOR_RANGE[0] <= FLOOR <= FLOOR_RANGE[1]


def test_the_battery_never_rises_between_end_and_charge_start():
    levels = [level(h) for h in range(PEAK_END, CHARGE_START + 1)]
    assert len(set(levels)) == 1 and levels[0] == 0.5


def test_charging_always_takes_more_than_the_battery_gains():
    assert all(to_refill(wh) > wh for wh in (1, 12, 30, 48))
    assert round(to_refill(30)) == 34


def test_both_sums():
    assert from_battery(DAY_END) == 30 == BATTERY_WH / 2
    assert saved_a_day() == 4.5 and charges_a_year() == 125
    assert LAPTOPS * LOAD_W / 1000 == 10 and 10 * DEMAND_CHARGE == 150


def test_a_high_level_protects_the_traveller_and_moves_little():
    by_key = {c.key: c for c in WHAT_IF.cells}
    assert by_key["1-2-3"].ledger.rows[1].value == 12 and "80%" in by_key["1-2-3"].headline
    assert by_key["1-2-1"].ledger.rows[1].value == by_key["1-2-2"].ledger.rows[1].value == 30
