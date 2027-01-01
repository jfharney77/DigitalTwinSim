"""The A3100's one idea: a drawer holds one disk of each group, so four away is one from each."""

from app.engine import ACT_PHASE, FIRST, NODE, WHAT_IF, drawer, misses, readable, simulate, worst
from app.facts import DISKS, DRAWERS, GROUP_DISKS, GROUPS, NODES, PER_DRAWER


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_disks_add_to_80_on_every_step():
    assert DISKS == 80 and PER_DRAWER == GROUPS == 4 and GROUP_DISKS == 20
    assert all(sum(r) == DISKS for r in _rows().values())


def test_the_drawers_hold_every_disk_once():
    for careless in (False, True):
        places = [p for n in range(NODES) for d in range(DRAWERS) for p in drawer(n, d, careless)]
        assert len(places) == len(set(places)) == DISKS


def test_no_drawer_holds_two_disks_of_one_group():
    for n in range(NODES):
        for d in range(DRAWERS):
            assert len({g for _, g, _ in drawer(n, d)}) == PER_DRAWER


def test_one_open_drawer_takes_one_disk_from_each_group():
    away = drawer(NODE, FIRST[2])
    assert FIRST in away and [misses(away, g) for g in range(GROUPS)] == [1, 1, 1, 1]
    assert _rows()["The drawer is pulled out"] == [76, 3, 1]


def test_two_drawers_in_different_nodes_take_every_group_to_the_limit():
    away = [*drawer(0, 0), *drawer(1, 0)]
    assert worst(away) == 2 and all(readable(away, g) for g in range(GROUPS))
    assert not readable([*away, (2, 0, 0)], 0)


def test_the_careless_box_has_the_same_ledger_and_cannot_read_a_group():
    rows = _rows()
    assert rows["And now another disk dies"] == rows["The same bad luck in a careless box"] == [75, 3, 2]
    four = drawer(NODE, 0, careless=True)
    assert readable(four, 0), "all four are in one node, which the rule allows"
    assert not readable([*four, (3, 0, 0)], 0) and worst([*four, (3, 0, 0)]) == 5


def test_a_whole_node_may_be_away():
    away = [p for d in range(DRAWERS) for p in drawer(0, d)]
    assert worst(away) == 5 and all(readable(away, g) for g in range(GROUPS))


def test_the_panel_agrees_with_the_story():
    said = {c.key: (c.headline, c.tone) for c in WHAT_IF.cells}
    assert said["0-1-1"][1] == "on" and said["1-1-1"][1] == "warn"
