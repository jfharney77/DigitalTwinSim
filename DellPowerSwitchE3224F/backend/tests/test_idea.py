"""The E3224F-ON's one idea: fibre reaches every outpost and powers none."""

from app.engine import ACT_PHASE, WHAT_IF, may_use_copper, outposts, simulate
from app.facts import FAR, FIBRE_PORTS, NEAR, OUTPOSTS, PLUG_USD, PLUGS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [int(r.value) for r in _act()[label].ledger.rows]


def test_the_year_in_outposts():
    assert [[int(r.value) for r in s.ledger.rows] for s in _act().values()] == [
        [0, 0, 24], [6, 0, 18], [6, 18, 0], [20, 4, 0], [19, 5, 0], [6, 18, 0]]


def test_fibre_connects_everybody_and_switches_nobody_on():
    before, after = _rows("Copper to everything near"), _rows("Fibre to all the others")
    assert after[0] == before[0] == NEAR and after[2] == 0 and after[1] == before[2] == FAR


def test_copper_ends_at_100_metres():
    assert may_use_copper(100) and not may_use_copper(100.1)


def test_a_far_outpost_never_works_without_its_own_live_socket():
    for far in range(0, OUTPOSTS + 1):
        for sockets in range(0, far + 1):
            for dead in range(0, sockets + 1):
                row = outposts(OUTPOSTS - far, far, copper=True, fibre=True, sockets=sockets, dead=dead)
                assert sum(row) == OUTPOSTS and min(row) >= 0
                assert row[0] - (OUTPOSTS - far) == sockets - dead


def test_no_power_failure_outside_touches_the_near_ones():
    for label in ("The electricity fails at the gate", "The whole street goes dark"):
        look = {k.region_id: k for k in _act()[label].looks}["near-cameras"]
        assert look.tone == "good" and look.cells[0].count == NEAR


def test_the_lines_fit_and_the_plugs_cost_what_the_page_says():
    assert FAR == 18 <= FIBRE_PORTS and PLUGS == 36 and PLUGS * PLUG_USD == 26_280


def test_a_site_with_nothing_far_away_doesn_t_need_this_switch():
    assert all("nothing to do" in c.headline for c in WHAT_IF.cells if c.key.startswith("0-"))
