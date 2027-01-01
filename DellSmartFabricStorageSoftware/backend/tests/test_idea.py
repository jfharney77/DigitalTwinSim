"""The register's one idea: servers ask one place, and it gives out addresses without guarding doors."""

from app.engine import ACT_PHASE, PAIRS, WHAT_IF, end_points, simulate
from app.facts import BASE_LICENCE, MAX_SERVERS_PER_PORT, MAX_SYSTEMS_PER_SERVER, RESTARTED, SERVERS, SYSTEMS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_pairs_add_to_480_on_every_step():
    assert PAIRS == 480 and all(s.ledger.total == 480 for s in _act().values())


def test_the_rows_are_the_story():
    assert [_rows(k) for k in _act()] == [[420, 0, 60], [450, 0, 30], [0, 480, 0], [0, 380, 100], [0, 350, 130]]


def test_no_data_passes_through_the_register():
    for s in simulate():
        for n in s.lines:
            if "register" in (n.source, n.target):
                assert n.weight <= 0.05, "only questions and answers go to the register"
            if n.tone == "second":
                assert "register" not in (n.source, n.target)


def test_only_servers_that_start_again_lose_their_storage():
    before, after = _rows("Two systems for the databases only")[1], _rows("An hour without the register")[1]
    assert before - after == RESTARTED * 6


def test_nobody_is_told_of_more_than_dell_tested():
    assert SYSTEMS <= MAX_SYSTEMS_PER_SERVER and SERVERS <= MAX_SERVERS_PER_PORT
    assert max(int(o) for o in WHAT_IF.knobs[1].options) == MAX_SYSTEMS_PER_SERVER


def test_this_company_outgrows_the_base_licence():
    assert end_points(SERVERS, SYSTEMS) == 68 > BASE_LICENCE and end_points(40, 8) == BASE_LICENCE
