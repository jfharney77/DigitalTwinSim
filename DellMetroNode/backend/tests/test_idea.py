"""The metro node's one idea: an array can leave while the servers work, after one last interruption."""

from app.engine import ACT_PHASE, WHAT_IF, interruptions, let_go, mirror, simulate
from app.facts import DATA_TB


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(state, region):
    return next(k for k in state.looks if k.region_id == region)


def test_all_the_data_are_somewhere_on_every_step():
    assert all(s.ledger.total == DATA_TB == 100 for s in _act())


def test_the_story_in_numbers():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[100, 0, 0], [100, 0, 0], [60, 40, 0], [0, 100, 0], [0, 0, 100], [0, 0, 100]]


def test_the_old_array_is_let_go_only_when_nothing_lies_on_it_alone():
    for percent in range(101):
        state = mirror(percent / 100)
        assert (let_go(*state) == (0, 0, DATA_TB)) == (state[0] == 0)


def test_the_servers_stop_once_and_never_again():
    stops = [int(_look(s, "stops-with").text) for s in _act()]
    assert stops == [0, 1, 1, 1, 1, 1]
    assert [_look(s, "server-1").text for s in _act()].count("stopped") == 1


def test_from_the_second_step_on_nothing_goes_round_the_metro_node():
    for s in _act()[1:]:
        assert not any(n.source == "servers" and n.target != "virtual-disk" for n in s.lines)


def test_one_renewal_saves_nothing_and_the_second_does():
    assert interruptions(1, 20, True) == interruptions(1, 20, False)
    assert interruptions(2, 20, True) < interruptions(2, 20, False)
    for c in WHAT_IF.cells:
        assert ("in place of" in c.headline) == (not c.key.endswith("-0")), c.key


def test_in_the_panel_the_old_array_goes_only_after_everything_is_copied():
    for c in WHAT_IF.cells:
        copied, leaves, _ = c.key.split("-")
        assert (c.ledger.rows[2].value == DATA_TB) == (copied == "2" and leaves == "1"), c.key
        assert ("can't be let go" in c.headline) == (copied != "2" and leaves == "1"), c.key
