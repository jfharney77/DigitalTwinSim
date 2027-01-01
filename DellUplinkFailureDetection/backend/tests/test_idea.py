"""The one idea: good ports are turned off so that servers with a second cable leave a dead end."""

from itertools import product

from app.engine import ACT_PHASE, lights_on, others_in_reach, outcome, ports_off, simulate
from app.facts import SERVERS, WAYS_UP

UPS = range(WAYS_UP + 1)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_server_is_counted_once_in_every_case():
    for left, right, function, cables in product(UPS, UPS, (False, True), (1, 2)):
        assert sum(outcome(left, right, function, cables)) == SERVERS
    assert all(s.ledger.total == SERVERS == 40 for s in _act().values())


def test_the_five_steps_of_the_story():
    assert _rows("Both switches have a way up") == [40, 0, 0]
    assert _rows("The left one loses both ways up") == [20, 20, 0]
    assert _rows("The same cut, and the lights go out") == [40, 0, 0]
    assert _rows("The right one loses its ways up as well") == [0, 0, 40]
    assert _rows("The left way up is back") == [40, 0, 0]
    assert ports_off(0, 2, True) == 40 and ports_off(0, 0, True) == 80 and ports_off(0, 2, False) == 0


def test_with_the_function_nobody_sends_into_a_dead_end():
    assert all(outcome(left, right, True, cables)[1] == 0 for left, right, cables in product(UPS, UPS, (1, 2)))


def test_ports_go_dark_only_when_the_last_way_up_is_gone():
    assert all(lights_on(up, True) == (up > 0) for up in UPS)
    assert ports_off(1, 1, True) == 0


def test_a_server_with_one_cable_is_never_better_off_with_it():
    for left, right in product(UPS, UPS):
        assert outcome(left, right, True, 1)[0] <= outcome(left, right, False, 1)[0]
        assert others_in_reach(left, right, True, 1) <= others_in_reach(left, right, False, 1)


def test_with_both_cut_off_the_function_costs_the_neighbours():
    assert others_in_reach(0, 0, False) == 19 and others_in_reach(0, 0, True) == 0
