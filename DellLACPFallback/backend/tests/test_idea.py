"""Fallback's one idea: one port is opened after a wait, and it is chosen once."""

from app.engine import ACT_PHASE, OPENED, after_installing, after_waiting, simulate
from app.facts import CABLES_EACH, SERVERS, SWAPPED, WAIT_SECONDS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_story_has_the_numbers_of_the_spec():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[40, 0, 0], [3, 37, 0], [3, 0, 37], [0, 3, 37], [0, 0, 40]]
    assert [s.readouts[0].value for s in _act()] == [f"{n} of 80" for n in (0, 37, 74, 77, 80)]


def test_the_figures_add_to_40_on_every_step():
    assert all(sum(r.value for r in s.ledger.rows) == SERVERS for s in _act())


def test_before_the_timer_has_run_out_nobody_without_a_system_is_in():
    for waited in range(WAIT_SECONDS):
        for rule in ("none", "fallback", "individual"):
            assert after_waiting(SERVERS, SWAPPED, waited=waited, rule=rule) == (SERVERS, 0, 0)


def test_waiting_longer_never_helps_a_server_with_swapped_cables():
    assert all(after_waiting(SERVERS, SWAPPED, waited=w) == OPENED for w in (15, 30, 60, 3600))


def test_whoever_speaks_uses_both_cables():
    out, one, both = after_installing(OPENED)
    assert one == 0 and both == SERVERS - SWAPPED and CABLES_EACH * both == 74


def test_the_open_port_of_a_swapped_server_is_unused_and_the_other_shut():
    step = next(s for s in _act() if s.label == "37 speak, and three still wait")
    by = {k.region_id: k.text for k in step.looks}
    assert by["swapped-port-a"] == "unused" and by["swapped-port-b"] == "shut" and by["swapped-b"] == "asks"
    assert not any(n.source == "swapped-port-a" for n in step.lines)
