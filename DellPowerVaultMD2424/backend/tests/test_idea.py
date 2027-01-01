"""The MD2424's one idea: when its server dies nothing is lost, and nothing can be read until two cables move."""

from app.engine import ACT_PHASE, AFTER_MIN, WHAT_IF, in_reach, simulate
from app.facts import SERVER_TB, SHELF_TB, TOTAL_TB, WORK_MIN


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_data_is_the_total_and_none_is_lost():
    assert all(s.ledger.total == TOTAL_TB and s.ledger.rows[2].value == 0 for s in _act().values())


def test_the_shelf_is_connected_to_one_server_at_most_on_every_step():
    for s in simulate():
        cards = {n.source for n in s.lines if n.target.startswith("module-")}
        assert len(cards) <= 1
        if cards:
            assert {n.target for n in s.lines} == {"module-1", "module-2"}


def test_a_dead_server_takes_everything_out_of_reach():
    assert _rows("The server dies, and the data is whole") == [0, TOTAL_TB, 0]


def test_moving_the_cables_brings_back_nothing_and_importing_does():
    assert in_reach(False, "spare", False) == 0 and in_reach(False, "spare", True) == SHELF_TB
    assert _rows("The spare takes the drives in") == [SHELF_TB, SERVER_TB, 0]


def test_what_was_inside_the_server_waits_for_the_server():
    assert in_reach(True, "spare", True) - in_reach(False, "spare", True) == SERVER_TB


def test_whoever_comes_within_70_minutes_makes_it_in_two_hours():
    assert AFTER_MIN - WORK_MIN == 70
    reach = {c.key: c.ledger.rows[0].value for c in WHAT_IF.cells}
    assert [reach[f"0-{i}-2"] for i in range(6)] == [SHELF_TB, SHELF_TB, SHELF_TB, 0, 0, 0]
    assert all(v == 0 for k, v in reach.items() if not k.startswith("0-"))
