"""The S5296F-ON's one idea: one box for two racks is one restart for two racks."""

from app.engine import ACT_PHASE, ALONE, ONE, PAIR, WHAT_IF, ports, reached, simulate, traffic
from app.facts import CABLES, OUT_GBPS, PORTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_in_ports():
    assert [[int(r.value) for r in s.ledger.rows] for s in _act().values()] == [
        [40, 0, 56], [40, 40, 16], [40, 40, 16], [0, 0, 96], [20, 20, 56], [0, 0, 96]]


def test_every_arrangement_fits_on_96_ports():
    for n in range(0, 25):
        for plan in (ONE, ALONE, PAIR):
            for restarting in (False, True):
                row = ports(n, plan, restarting)
                assert sum(row) == PORTS == 96 and min(row) >= 0


def test_with_one_switch_a_restart_leaves_nobody_and_with_a_pair_everybody():
    for n in range(1, 25):
        assert reached(n, ONE, True) == 0
        assert reached(n, PAIR, True) == 2 * n
        assert reached(n, ALONE, True) == n


def test_the_servers_on_the_right_are_dark_in_the_step_that_says_so():
    s = _act()["New software, and both racks go dark"]
    assert {k.region_id: k.tone for k in s.looks}["servers-right"] == "warn" and not s.lines


def test_never_more_than_800_gigabits_leave_one_box():
    for n in range(1, 25):
        wanted, fits = traffic(n, ONE, False)
        assert fits <= OUT_GBPS == 800 and wanted == 2 * n * CABLES * 25
    assert traffic(20, ONE, False) == (2000, 800)
    assert traffic(20, PAIR, False) == (2000, 1200) and traffic(20, PAIR, True) == (1000, 600)


def test_24_servers_a_rack_is_where_the_single_switch_is_full():
    assert ports(24, ONE, False)[2] == 0
    assert len(WHAT_IF.cells) == 30
