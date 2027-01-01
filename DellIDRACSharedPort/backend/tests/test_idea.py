"""The shared port's one idea: one cable for both is one fault for both."""

from app.engine import ACT_PHASE, OWN_SAME, OWN_SECOND, SHARED, STEP_IN, WHAT_IF, answers, host_reaches_its_idrac, ports, simulate
from app.facts import SERVERS, SWITCH_PORTS

WAYS = (SHARED, STEP_IN, OWN_SAME, OWN_SECOND)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_there_are_twenty_servers_on_every_step():
    assert all(s.ledger.total == SERVERS == 20 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[20, 0, 0], [20, 0, 0], [15, 0, 5], [0, 0, 20], [0, 20, 0]]
    assert [s.readouts[0].value for s in _act().values()] == ["40", "20", "20", "20", "40"]


def test_with_one_shared_socket_no_fault_of_cable_or_switch_leaves_an_idrac():
    for trouble in ("cable", "switch"):
        assert answers(SHARED, trouble)[1] == 0 < answers(SHARED, trouble)[2]


def test_with_a_second_switch_no_idrac_is_ever_silenced():
    assert all(answers(OWN_SECOND, t, s)[2] == 0 for t in ("none", "off", "cable", "switch") for s in (False, True))


def test_a_cable_of_its_own_in_the_same_switch_is_only_half_a_way_out():
    assert answers(OWN_SAME, "cable") == (19, 1, 0) and answers(OWN_SAME, "switch") == (0, 0, 20)


def test_the_servers_that_answer_never_depend_on_the_idracs_socket():
    for trouble in ("none", "off", "cable", "switch"):
        assert len({answers(w, trouble)[0] for w in WAYS}) == 1


def test_from_its_own_system_a_shared_idrac_needs_a_vlan():
    assert not host_reaches_its_idrac(SHARED, own_vlan=False) and host_reaches_its_idrac(SHARED, own_vlan=True) and host_reaches_its_idrac(OWN_SECOND, own_vlan=False)


def test_sharing_saves_one_port_a_server():
    assert ports(OWN_SAME) - ports(SHARED) == SERVERS and ports(OWN_SAME) <= SWITCH_PORTS


def test_the_reader_finds_a_silent_rack_and_a_way_out():
    said = {c.key: c for c in WHAT_IF.cells}
    assert said["0-3-0"].ledger.rows[2].value == 20 and said["3-3-0"].ledger.rows[2].value == 0
