"""The spanning tree's one idea: a good cable is held back so that there is no ring, and the lowest number decides which."""

from app.engine import ACT_PHASE, election, plan, simulate
from app.facts import CABLES, NUMBERS, TOTAL_GBPS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_three_cables_are_the_total_on_every_step():
    assert all(s.ledger.total == TOTAL_GBPS == 300 for s in _act().values())


def test_one_tree_holds_back_exactly_one_cable_and_never_closes_a_ring():
    for old in (False, True):
        for rule in ("one", "chosen"):
            states = plan(rule, None, old)["cables"]
            assert list(states.values()).count("held back") == 1 and list(states.values()).count("carries") == 2


def test_any_one_cable_may_break_and_everybody_still_reaches_everybody():
    for rule in ("one", "chosen", "two"):
        for old in (False, True):
            for broken in CABLES:
                p = plan(rule, broken, old)
                assert list(p["cables"].values()).count("carries") == 2 and all(w in (1, 2) for w in p["ways"])


def test_the_head_is_the_lowest_number_and_nothing_else():
    assert election(["A", "B", "C"]) == "A" and election(["A", "B", "C", "old"]) == "old" == min(NUMBERS, key=NUMBERS.get)
    assert plan("chosen", None, True)["heads"] == ["A"]


def test_the_old_switch_changes_the_way_and_not_the_sums():
    before, after = "One tree, and one cable is held back", "An old switch is plugged in"
    assert _rows(before) == _rows(after) == [200, 100, 0]
    assert plan("one")["ways"] == [1] and plan("one", None, True)["ways"] == [2]
    assert plan("one")["cables"]["BC"] == plan("one", None, True)["cables"]["AB"] == "held back"


def test_two_trees_use_every_cable_and_each_tree_still_two():
    p = plan("two", None, True)
    assert set(p["cables"].values()) == {"carries"} and p["ways"] == [1, 2]
    assert all(sum(i in t for t in p["trees"].values()) == 2 for i in (0, 1))


def test_without_a_tree_only_a_torn_cable_saves_the_network():
    assert set(plan("none")["cables"].values()) == {"flooded"}
    assert list(plan("none", "AC")["cables"].values()).count("carries") == 2
