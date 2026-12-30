"""NetWorker's one idea: the storage node carries no data any more, and no backup starts without it."""

from app.engine import ACT_PHASE, WHAT_IF, node_hours, roads, simulate
from app.facts import NIGHT_HOURS, SERVERS, TB_EACH, TOTAL_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_terabyte_is_on_one_road_on_every_step():
    assert all(s.ledger.total == TOTAL_TB == 40 for s in _act().values())
    assert all(abs(sum(roads(n, k)) - TOTAL_TB) < 1e-9 for n in range(SERVERS + 1) for k in (1, 4, 10, 20))


def test_the_old_way_takes_twenty_hours():
    assert _rows("The old way, through the middle") == [40, 0, 0, 0] and node_hours(TOTAL_TB) == 20


def test_sent_straight_the_node_has_orders_and_no_data():
    s = _act()["Each server sends its own"]
    assert _rows(s.label) == [0, 2, 38, 0]
    assert any(n.source == "node" and n.target == "store" and n.label == "orders" for n in s.lines)
    assert not any(n.source == "servers" and n.target == "node" for n in s.lines)


def test_a_server_that_cannot_reach_the_store_is_still_protected():
    assert _rows("Two servers take the old road") == [2 * TB_EACH, 1.8, 34.2, 0]


def test_with_the_node_off_nothing_is_protected_although_it_carried_nothing():
    assert roads(0)[0] == 0 and _rows("The node is switched off") == [0, 0, 0, TOTAL_TB]
    assert not _act()["The node is switched off"].lines
    assert all(c.ledger.rows[3].value == TOTAL_TB for c in WHAT_IF.cells if c.key.endswith("-1"))


def test_the_first_night_sends_everything_on_either_road():
    for behind in (0, 2, SERVERS):
        through, straight, known, bare = roads(behind, 1)
        assert through + straight == TOTAL_TB and known == bare == 0


def test_eight_servers_fill_the_nodes_night():
    assert node_hours(roads(8)[0]) == NIGHT_HOURS < node_hours(roads(9)[0])
