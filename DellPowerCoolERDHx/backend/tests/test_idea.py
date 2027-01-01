"""The eRDHx's one idea: air that never meets the room may be hot, and then warm water is cold enough."""

from app.engine import ACT_PHASE, WHAT_IF, caught, closed_air, simulate, split
from app.facts import MAX_KW, REACH, RISE, SERVER_KW, SERVERS, WARMEST_AIR, WARMEST_WATER


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_heat_adds_to_64_on_every_step():
    assert SERVERS * SERVER_KW == 64 <= MAX_KW
    assert all(abs(sum(r) - 64) < 1e-9 for r in _rows().values())


def test_the_steps_with_the_same_water():
    rows = _rows()
    assert rows["An open rack in the hall"] == [0, 16, 48]
    assert rows["An ordinary door with cold water"] == [64, 0, 0]
    assert rows["The same door with warm water"] == [11, 13, 40]
    assert rows["The same water, and the rack is closed"] == [64, 0, 0]
    assert rows["The fans stop"] == [0, 0, 64]


def test_the_air_in_the_circle_follows_from_the_balance():
    for water in range(20, 40):
        inlet = closed_air(water)
        assert abs(REACH * (inlet + RISE - water) - RISE) < 0.05, "the cooler takes out what the servers put in"
        assert closed_air(water + 1) - inlet == 1


def test_dells_own_limit_comes_out():
    assert closed_air(WARMEST_WATER) == WARMEST_AIR == 40 and closed_air(34) == 38
    assert split("closed", WARMEST_WATER)[2] == 0 and split("closed", WARMEST_WATER + 1)[2] == 64


def test_the_closed_rack_gives_the_room_nothing():
    assert all(split("closed", w, n)[1] == 0 for w in range(15, 45) for n in range(1, 11))


def test_the_open_door_catches_all_with_cold_water_and_half_with_warm():
    assert caught(20) == 1 and round(caught(34), 2) == 0.46


def test_the_warmest_water_for_eight_servers():
    warmest = {k: max(w for w in range(15, 45) if split(k, w)[2] == 0) for k in ("door", "closed")}
    assert warmest == {"door": 27, "closed": 36}


def test_every_answer_adds_up_to_the_servers_chosen():
    for c in WHAT_IF.cells:
        assert c.ledger.total == (16, 32, 64, 80)[int(c.key[-1])]
