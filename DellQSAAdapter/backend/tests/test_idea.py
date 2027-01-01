"""The QSA adapter's one idea: one lane of traffic takes a port of four."""

from app.engine import ACT_PHASE, ALL_LANES, count, fill, free_ports, front_with, simulate
from app.facts import CABLE_PRICE, LANES, SLEEVE_PRICE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_lanes_add_to_32_on_every_step():
    assert all(s.ledger.total == ALL_LANES == 32 for s in _act().values())


def test_every_sleeve_blocks_exactly_three_lanes_and_fills_a_port():
    for n in range(5):
        front = front_with(*["sleeve"] * n)
        used, blocked, free = count(front)
        assert (used, blocked) == (16 + n, 3 * n)
        assert free_ports(front) == 4 - n and free == free_ports(front) * LANES


def test_the_trace_is_the_spec_s_table():
    assert _rows("Four links to other switches") == [16, 0, 0, 16]
    assert _rows("The firewall gets a sleeve") == [16, 1, 3, 12]
    assert _rows("Three more of the same") == _rows("The ninth cable finds no port") == [16, 4, 12, 0]
    assert _rows("One cable with four ends") == [16, 4, 0, 12]
    assert _rows("The line across the road") == [16, 5, 3, 8]


def test_one_split_cable_carries_what_four_sleeves_did():
    assert _rows("One cable with four ends")[1] == _rows("Three more of the same")[1]
    assert 4 * SLEEVE_PRICE - CABLE_PRICE == 601


def test_no_step_counts_a_port_with_a_sleeve_as_free():
    for s in _act().values():
        looks = {k.region_id: k for k in s.looks}
        free = [i for i in range(1, 9) if looks[f"port-{i}"].text == "free"]
        assert all({c.tone for c in looks[f"port-{i}"].cells} == {"off"} for i in free)
        assert looks["ports-free"].text == f"{len(free)} of 8"


def test_the_panel_turns_where_the_ports_run_out():
    assert fill(4, False, False)[0] == 4 and fill(5, False, False)[0] == 4
    assert fill(8, True, False) == (8, 24, 0, 8, 2)
    assert fill(3, False, True)[0] == 2, "in pairs, a sleeve costs two ports"
    for n in range(1, 9):
        for split in (False, True):
            for pairs in (False, True):
                _, used, blocked, free, left = fill(n, split, pairs)
                assert min(used, blocked, free, left) >= 0 and used + blocked + free == ALL_LANES
