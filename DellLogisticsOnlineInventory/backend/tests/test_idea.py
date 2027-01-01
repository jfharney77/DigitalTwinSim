"""The one idea: the shelf waits for the van, as long as the cupboard, the list and the servers agree."""

from app.engine import ACT_PHASE, WHAT_IF, hours, simulate, split
from app.facts import COMPARTMENTS, FAULTS, FIRST_LIST, HOURS_BY_VAN, HOURS_FROM_SHELF, UNSCANNED


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(s):
    return [r.value for r in s.ledger.rows]


def _cells(s, region):
    return {c.tone: c.count for k in s.looks if k.region_id == region for c in k.cells}


def test_the_years_faults_are_twenty_on_every_step():
    assert all(s.ledger.total == FAULTS == 20 for s in _act())
    assert [_rows(s) for s in _act()] == [[0, 20, 0], [15, 5, 0], [11, 5, 4], [4, 16, 0], [16, 4, 0]]


def test_hours_follow_from_one_and_five_and_nothing_else():
    assert [hours(_rows(s)[0]) for s in _act()] == [100, 40, 56, 84, 36]
    for s in _act():
        shelf, never, gone = _rows(s)
        assert s.readouts[0].value == str(int(shelf * HOURS_FROM_SHELF + (never + gone) * HOURS_BY_VAN))


def test_the_list_only_changes_when_something_is_scanned():
    hurried = _act()[2]
    assert _cells(hurried, "screen") == {"second": COMPARTMENTS}
    assert _cells(hurried, "cupboard")["off"] == UNSCANNED


def test_a_part_for_a_server_that_has_gone_mends_nothing():
    assert split(FIRST_LIST, 0, COMPARTMENTS) == (0, FAULTS, 0)
    assert [split(FIRST_LIST, 0, r)[0] for r in (0, 5, 10, 15, 20)] == sorted([split(FIRST_LIST, 0, r)[0] for r in (0, 5, 10, 15, 20)], reverse=True)


def test_with_a_cupboard_the_van_drives_to_it_and_without_one_to_the_server():
    first, second = _act()[:2]
    assert [(n.source, n.target) for n in first.lines if n.source == "van"] == [("van", "servers")]
    assert [(n.source, n.target) for n in second.lines if n.source == "van"] == [("van", "cupboard")]


def test_every_answer_of_the_panel_keeps_the_twenty():
    assert all(c.ledger.total == FAULTS for c in WHAT_IF.cells)
