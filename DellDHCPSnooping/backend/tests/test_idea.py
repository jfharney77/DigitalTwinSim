"""DHCP snooping's one idea: the switch believes a port and not a server, so it can also shut out the real one."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, morning, simulate
from app.facts import COMPUTERS, FIRST


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _bin(label):
    return {c.tone: c.count for c in next(k for k in _act()[label].looks if k.region_id == "bin").cells}


def test_every_computer_is_counted_once():
    assert all(s.ledger.total == COMPUTERS == 40 for s in _act().values())
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[40, 0, 0], [14, 26, 0], [40, 0, 0], [0, 0, 40], [40, 0, 0]]


@pytest.mark.parametrize("first", range(0, 41, 5))
def test_with_the_function_on_nobody_has_a_false_address_unless_the_box_is_marked(first):
    for office in (True, False):
        assert morning(first, snooping=True, office_trusted=office)[1] == 0
    assert morning(first, snooping=True, office_trusted=False, box_trusted=True)[1] == first


def test_without_any_mark_nobody_gets_an_address_at_all():
    assert morning(0, snooping=True, office_trusted=False)[:3] == (0, 0, COMPUTERS)


def test_forgetting_the_mark_is_worse_than_no_protection():
    assert morning(FIRST, snooping=False, office_trusted=False)[0] == 14 > morning(FIRST, snooping=True, office_trusted=False)[0]


def test_the_bin_holds_26_false_answers_and_then_40_right_ones_as_well():
    assert _bin("Somebody plugs in a box from home") == {}
    assert _bin("Answers count only from one port") == {"warn": 26}
    assert _bin("The real server moves, and nobody tells the switch") == {"warn": 26, "good": 40}


def test_the_mark_is_on_one_port_only():
    for s in _act().values():
        marked = [k.region_id for k in s.looks if k.text == "trusted"]
        assert len(marked) <= 1 and "port-17" not in marked


def test_marking_the_wrong_port_lets_the_false_server_in():
    marked = next(k for k in WHAT_IF.knobs if k.id == "marked").options.index("the port of the box from home")
    cell = next(c for c in WHAT_IF.cells if c.key == f"1-{marked}-2")
    assert [r.value for r in cell.ledger.rows] == [0, 26, 14]
