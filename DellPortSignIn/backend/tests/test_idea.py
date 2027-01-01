"""802.1X's one idea: a device that can't answer gets in too, but only when the wait is over and the server is there."""

from app.engine import ACT_PHASE, WHAT_IF, groups, simulate, total
from app.facts import DEVICES, SILENT, SLOW_SECONDS, STRANGERS, WAIT_SECONDS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_all_100_devices_are_counted_on_every_step():
    assert all(s.ledger.total == DEVICES == 100 for s in _act().values())
    for seconds in range(0, 120):
        for wait in (10, 45, 90):
            for server in (True, False):
                assert sum(total(groups(seconds, wait, server))) == DEVICES


def test_a_silent_device_never_gets_in_before_the_wait_is_over():
    for wait in (10, 45, 90):
        assert all(groups(s, wait, True)["silent"][0] == 0 for s in range(wait))
        assert groups(wait, wait, True)["silent"] == (SILENT, 0, 0)


def test_a_stranger_never_gets_in():
    assert all(groups(s, w, up)["strangers"][0] == 0 for s in range(120) for w in (10, 90) for up in (True, False))


def test_nothing_passes_a_shut_socket():
    for s in _act().values():
        cells = {k.region_id: k for k in s.looks}
        for n in s.lines:
            if n.target.startswith("door-") and n.moving:
                assert any(c.tone == "good" for c in cells[n.source].cells)


def test_a_second_server_makes_the_bad_monday_an_ordinary_one():
    cells = {c.key: [r.value for r in c.ledger.rows] for c in WHAT_IF.cells}
    assert cells["4-2-2"] == cells["4-2-0"] == _rows("The switch gives up asking") == [95, 0, STRANGERS]
    assert cells["4-2-1"] == _rows("The server in the cellar is down") == [0, 0, 100]


def test_the_wait_has_to_be_longer_than_the_slowest_laptop_needs():
    assert total(groups(SLOW_SECONDS, SLOW_SECONDS, True)) == (95, 0, 5)
    assert total(groups(SLOW_SECONDS - 1, SLOW_SECONDS - 1, True)) == (87, 0, 13)
    assert _rows("A shorter wait, and eight laptops outside") == [87, 0, 13]
    assert total(groups(WAIT_SECONDS, WAIT_SECONDS, True))[0] == 95
