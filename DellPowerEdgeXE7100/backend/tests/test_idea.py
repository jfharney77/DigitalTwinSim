"""The XE7100's one idea: the seventh server ends the rolling, long before the rack is full."""

from app.engine import ACT_PHASE, equipment, server_kg, servers_to_unload, simulate
from app.facts import DISK_KG, DISKS, FIT, GEAR_KG, RACK_KG, ROLLING_KG, SERVER_KG, STANDING_KG


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _look(state, rid):
    return next(k for k in state.looks if k.region_id == rid)


def test_the_standing_limit_is_the_total_on_every_step():
    assert all(s.ledger.total == STANDING_KG == 1360 for s in _act().values())


def test_rolling_counts_the_equipment_and_standing_adds_the_rack():
    for s in _act().values():
        rack, servers, gear, _ = (r.value for r in s.ledger.rows)
        assert rack == RACK_KG
        assert _look(s, "rolling").text == f"{servers + gear:,.0f} kg"
        assert _look(s, "standing").text == f"{rack + servers + gear:,.0f} kg"


def test_the_seventh_is_the_one_whether_or_not_the_rack_counts():
    for own in (0, RACK_KG):
        most = max(n for n in range(FIT + 1) if own + equipment(n, 0, GEAR_KG) <= ROLLING_KG)
        assert most == 6
    assert ROLLING_KG - equipment(7, 0, 0) == 20


def test_all_eight_may_stand():
    assert RACK_KG + equipment(FIT, 0, GEAR_KG) == 1296 < STANDING_KG


def test_a_rack_over_the_limit_never_moves():
    for s in _act().values():
        over = equipment(0, 0, 0) + s.ledger.rows[1].value + s.ledger.rows[2].value > ROLLING_KG
        way = next(n for n in s.lines if n.target == "place")
        assert way.moving == (not over)
        assert (_look(s, "wheels").text == "must stay") == over


def test_taking_out_disks_leaves_the_server_around_them_alone():
    assert abs(server_kg(0) + DISKS * DISK_KG - SERVER_KG) < 1e-9


def test_three_servers_is_the_least_that_have_to_be_unloaded():
    assert servers_to_unload(FIT, GEAR_KG) == 3
    assert equipment(FIT, 200, GEAR_KG) == 1038 > ROLLING_KG >= equipment(FIT, 300, GEAR_KG) == 971


def test_the_stack_is_the_ledger_and_crosses_only_the_rolling_line_from_the_seventh_server():
    for s in _act().values():
        (b,) = s.bars
        wheels, feet = (m.at for m in b.marks)
        top = sum(p.share for p in b.parts)
        rack, servers, gear, free = (r.value for r in s.ledger.rows)
        assert abs(top / feet * STANDING_KG - (rack + servers + gear)) < 1
        assert top < feet
        assert (top > wheels) == (servers + gear > ROLLING_KG)
        assert any(p.tone == "warn" for p in b.parts) == (top > wheels)
    crossed = [label for label, s in _act().items() if any(p.tone == "warn" for p in s.bars[0].parts)]
    assert crossed == ["The seventh server", "The eighth server"]
