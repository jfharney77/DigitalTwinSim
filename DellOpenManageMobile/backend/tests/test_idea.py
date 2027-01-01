"""The one idea: a phone reaches a server on no network, if somebody stands there and presses a button."""

from app.engine import ACT_PHASE, NETWORK_DOWN, NEW, READ_ONLY, READ_WRITE, RUNNING, SWITCHED_OFF, metres, reach, simulate
from app.facts import SERVERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_every_server_is_counted_once():
    for n in range(SERVERS + 1):
        for day in (NEW, RUNNING, NETWORK_DOWN):
            for allowed in (READ_WRITE, READ_ONLY, SWITCHED_OFF):
                assert sum(reach(n, day, allowed)) == SERVERS and min(reach(n, day, allowed)) >= 0


def test_the_rows_are_the_story():
    rows = [[r.value for r in s.ledger.rows] for s in _act().values()]
    assert rows == [[20, 0, 0], [0, 20, 0], [0, 0, 20], [0, 20, 0], [10, 10, 0], [20, 0, 0]]


def test_the_radio_carries_nowhere_before_the_button_is_pressed():
    assert metres(False, False) == metres(False, True) == 0
    assert metres(True, False) == 1 < metres(True, True) == 10


def test_the_phone_speaks_to_the_radio_only_when_the_lamp_is_on():
    for s in simulate():
        if any({n.source, n.target} == {"phone", "radio"} for n in s.lines):
            assert next(k.text for k in s.looks if k.region_id == "button") == "lamp is on"


def test_a_phone_that_may_only_read_gives_no_server_an_address():
    assert reach(SERVERS, NEW, READ_ONLY) == (SERVERS, 0, 0) and reach(SERVERS, NETWORK_DOWN, READ_ONLY) == (0, SERVERS, 0)


def test_without_a_network_only_servers_with_the_radio_are_in_reach_of_a_phone():
    assert all(reach(n, NETWORK_DOWN)[1] == n for n in range(SERVERS + 1))
