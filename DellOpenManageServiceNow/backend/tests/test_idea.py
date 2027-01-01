"""The link's one idea: three lists about one fault read the same, for as long as the link holds."""

from app.engine import ACT_PHASE, LINKS, lists, simulate
from app.facts import AFTER_PASSWORD, AT_DELL, FAULTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_month_accounts_for_its_40_faults():
    assert all(s.ledger.total == FAULTS == 40 for s in _act().values())
    for link in LINKS:
        for early in range(0, 13):
            for late in range(0, 25):
                found = lists(link, early, late)
                assert sum(found) == FAULTS and min(found) >= 0


def test_the_counts_of_the_act():
    assert _rows("Tickets typed in by hand") == [10, 12, 18]
    assert _rows("The console is linked to the help desk") == [28, 12, 0]
    assert _rows("Dell's cases come along") == [40, 0, 0]
    assert _rows("Four tickets closed too early") == [36, 4, 0]
    assert _rows("The password runs out") == [31, 0, 9]


def test_a_working_link_leaves_no_fault_without_a_ticket():
    for link in ("console", "both"):
        for early in range(9):
            assert lists(link, early)[2] == 0


def test_only_dells_cases_keep_the_first_connection_from_being_enough():
    assert lists("both")[0] - lists("console")[0] == AT_DELL


def test_a_fault_after_the_password_ran_out_never_counts_as_agreed():
    for late in range(0, 25):
        assert lists("both", 0, late) == (FAULTS - late, 0, late)
    last = _act()["The password runs out"]
    assert not any(n.moving for n in last.lines if "link" in (n.source, n.target) and "dell-cases" != n.source)
    assert _rows("The password runs out")[2] == AFTER_PASSWORD


def test_the_two_boards_show_the_same_40_places():
    for s in _act().values():
        cells = {k.region_id: sum(c.count for c in k.cells) for k in s.looks}
        assert cells["console"] == cells["help-desk"] == FAULTS
