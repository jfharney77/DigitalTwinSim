"""The breakout cable's one idea: four links that share nothing but the plug, and so the repair."""

from itertools import product

from app.engine import ACT_PHASE, EMPTY, NONE, WHOLE, WORKS, after, blameless, online, simulate, tally, thick_pulled, thin_pulled
from app.facts import COPPER_PRICE, END_GBPS, ENDS, OPTICAL_PRICE, PORT_GBPS, POSSIBLE


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_eight_possible_links_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[4, 0, 0, 4], [3, 0, 1, 4], [0, 0, 4, 4], [4, 4, 0, 0], [0, 4, 4, 0]]
    assert all(s.ledger.total == POSSIBLE == 8 for s in _act())


def test_servers_on_the_network():
    assert [_look(s, "online").text for s in _act()] == ["4 of 4", "3 of 4", "0 of 4", "4 of 4", "4 of 4"]


def test_a_thin_plug_changes_one_link_and_the_thick_one_always_four():
    for server in range(1, ENDS + 1):
        assert sum(x != y for x, y in zip(WHOLE, thin_pulled(WHOLE, server))) == 1
        assert WORKS not in thick_pulled(thin_pulled(WHOLE, server))
    assert thick_pulled(EMPTY) == EMPTY == (NONE,) * ENDS
    assert tally(thick_pulled(WHOLE), EMPTY) == (0, 4, 4)


def test_three_servers_are_off_with_nothing_wrong():
    repair = _act()[2]
    assert _look(repair, "blameless").text == "3 servers"
    assert blameless(thin_pulled(WHOLE, 2), EMPTY, 2) == 0


def test_with_two_switches_no_single_plug_takes_a_server_off():
    pulls = [thick_pulled(WHOLE), *(thin_pulled(WHOLE, n) for n in range(1, ENDS + 1))]
    for pulled in pulls:
        assert all(online(pulled, WHOLE)) and all(online(WHOLE, pulled))
    assert all(after("other", event, kind)[1] == ENDS for event, kind in product(("loose", "change", "switch"), (True, False)))


def test_separate_cables_lose_one_link_in_the_same_repair():
    assert after("no", "change", True) == ((0, 4, 4), 0)
    assert after("no", "change", False) == ((3, 1, 4), 3)


def test_every_working_wire_has_the_same_speed():
    for s in _act():
        assert {k.text for k in s.looks if k.region_id.startswith("wire-") and k.tone in ("on", "second")} <= {f"{END_GBPS} Gb/s"}
    assert END_GBPS * ENDS == PORT_GBPS


def test_the_prices_in_the_prose():
    assert COPPER_PRICE / ENDS == 114.75 and round(OPTICAL_PRICE / ENDS, 2) == 351.90
    assert 2 * COPPER_PRICE == 918 and 2 * COPPER_PRICE / ENDS == 229.5
