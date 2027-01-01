"""The vCenter integration's one idea: no machine stops, for as long as one server's work fits on the others."""

from app.engine import ACT_PHASE, WHAT_IF, highest, load_on_others, places_for, simulate
from app.facts import EACH, EACH_LATER, PLACES, SERVERS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(s):
    return [r.value for r in s.ledger.rows]


def _running(s):
    """Machines counted from the coloured cells of all eight servers."""
    return sum(c.count for k in s.looks if k.region_id.startswith("server-") for c in k.cells if c.tone != "off")


def test_the_servers_add_to_eight_and_one_is_away_at_most():
    assert [_rows(s) for s in _act()] == [[0, 0, 8], [0, 1, 7], [4, 1, 3], [8, 0, 0], [0, 0, 8]]
    assert all(s.ledger.total == SERVERS and _rows(s)[1] <= 1 for s in _act())


def test_no_machine_is_ever_lost():
    counted = [_running(s) for s in _act()]
    assert counted == [SERVERS * EACH] * 4 + [SERVERS * EACH_LATER] == [112, 112, 112, 112, 144]
    for s, n in zip(_act(), counted):
        assert {k.region_id: k.text for k in s.looks}["machines"] == str(n)


def test_no_server_holds_more_than_it_has_places_for():
    for s in simulate():
        for k in s.looks:
            if k.region_id.startswith("server-"):
                assert sum(c.count for c in k.cells) == PLACES, (s.label, k.region_id)


def test_the_limit_is_worked_out_from_the_number_of_servers():
    assert (highest(2), highest(4), highest(8)) == (0.5, 0.75, 0.875)
    assert abs(load_on_others(8, EACH) - 0.8) < 1e-9 and round(load_on_others(8, EACH_LATER), 2) == 1.03
    assert places_for(EACH_LATER, 7, EACH_LATER) == 14


def test_the_panel_agrees_with_the_limit():
    servers, full = ([int(o.rstrip("%")) for o in k.options] for k in WHAT_IF.knobs)
    for c in WHAT_IF.cells:
        i, j = map(int, c.key.split("-"))
        assert (c.tone == "good") == (full[j] / 100 <= highest(servers[i]) + 1e-9), (servers[i], full[j], c.headline)


def test_a_second_failure_leaves_six_at_93_percent():
    assert round(SERVERS * EACH / 6 / PLACES, 2) == 0.93
