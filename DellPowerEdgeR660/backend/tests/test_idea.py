"""The R660's one idea: 700 W of processor in one rack unit, and the fans' row grows fastest."""

from app.engine import ACT_PHASE, FANS_FULL_W, fan_watts, simulate
from app.machine import CPU_W, SUPPLY_W, C


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return {r.label: r.value for r in _act()[label].ledger.rows}


def test_the_ledger_is_the_servers_power_on_every_step():
    for s in _act().values():
        assert s.ledger.total == s.power_watts, s.label


def test_the_act_starts_where_the_power_on_ended():
    assert _act()["Hardly working"].power_watts == C.watts[-1]


def test_both_processors_reach_their_limit():
    assert _rows("Both processors flat out")["Two processors"] == 2 * CPU_W == 700


def test_the_fans_grow_by_the_largest_factor_as_the_question_says():
    idle, full = _rows("Hardly working"), _rows("Both processors flat out")
    growth = {k: full[k] / idle[k] for k in idle}
    assert max(growth, key=growth.get) == "Fans"
    assert 5 < growth["Two processors"] < 7
    assert full["Fans"] > full["10 flash drives"]


def test_fan_power_follows_the_cube_of_speed():
    assert fan_watts(100) == FANS_FULL_W
    assert abs(FANS_FULL_W * (0.9 / 0.3) ** 3 / FANS_FULL_W - 27) < 1e-9
    assert 5 < fan_watts(55) / fan_watts(30) < 7


def test_one_supply_carries_the_worst_step_and_the_smaller_one_would_not():
    worst = max(s.power_watts for s in simulate())
    assert 1100 < worst < SUPPLY_W


def test_forty_of_them_need_the_fifty_kilowatts_the_build_sheet_quotes():
    assert 45_000 < 40 * _act()["Both processors flat out"].power_watts < 52_000
