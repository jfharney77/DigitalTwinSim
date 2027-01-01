"""SONiC's one idea: parts can go one at a time, because the chip keeps its own table."""

from app.engine import ACT_PHASE, everything, restart, simulate
from app.facts import NEIGHBOURS, PARTS, PLACES, WRITES_THE_CHIP


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_parts_add_to_ten_on_every_step():
    assert len(set(PARTS)) == len(PARTS) == 10
    assert all(s.ledger.total == 10 for s in _act().values())


def test_the_counts_of_the_story():
    assert [s.ledger.rows[1].value for s in _act().values()] == [0, 1, 1, 1, 2, 10]


def test_seven_parts_can_go_alone_and_three_cannot():
    stops = {p for p in PARTS if not restart(p).packets}
    assert stops == {"database", "syncd", "swss"} and len(PARTS) - len(stops) == 7


def test_packets_stop_only_when_the_table_is_written_anew():
    for p in PARTS:
        e = restart(p)
        assert e.packets == (not set(e.away) & set(WRITES_THE_CHIP))
    assert not everything().packets and set(everything().away) == set(PARTS)


def test_a_place_that_disappears_stays_in_the_chip_only_while_bgp_is_away():
    assert restart("bgp", neighbour_leaves=True).wrong == PLACES // NEIGHBOURS == 10
    assert restart("bgp").wrong == restart("pmon", neighbour_leaves=True).wrong == 0


def test_every_part_speaks_only_to_the_database():
    for s in simulate():
        for n in s.lines:
            if n.source in PARTS and n.target in PARTS:
                assert "database" in (n.source, n.target)
            if n.target == "table" and n.source in PARTS:
                assert n.source == "syncd"
