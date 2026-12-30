"""The Z9864F-ON's one idea: its ports run out before its speed does."""

from app.engine import ACT_PHASE, plan, ports, simulate
from app.facts import CAGES, MAX_PORTS, TOTAL_TBPS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_speed_bought_is_the_total_on_every_step():
    assert all(s.ledger.total == TOTAL_TBPS == 51.2 for s in _act().values())


def test_ports_are_counted_from_the_cages_and_never_pass_the_limit():
    for ways in (1, 2, 4, 8):
        for split in range(CAGES + 1):
            cut, whole, dark = plan(split, ways)
            assert ports(cut, whole, ways) <= MAX_PORTS and min(cut, whole, dark) >= 0 and cut + whole + dark == CAGES


def test_two_and_four_lose_nothing_and_eight_leaves_24_dark():
    assert _rows("Cut in two")[2] == _rows("Cut in four")[2] == 0
    assert _rows("Cut in eight, and the ports run out") == [32.0, 0, 19.2]
    assert plan(CAGES, 8) == (40, 0, 24)


def test_36_is_the_most_eight_way_cages_with_nothing_dark():
    best = max(n for n in range(CAGES + 1) if plan(n, 8)[2] == 0)
    assert best == 36 and ports(*plan(36, 8)[:2], 8) == 316
    assert 37 * 8 + (CAGES - 37) == 323 > MAX_PORTS


def test_the_way_out_costs_32_server_ports():
    assert 320 - 36 * 8 == 32
