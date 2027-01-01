"""The plug-in's one idea: deleting is a note in VMware's book, and the array has to be told."""

from app.engine import ACT_PHASE, WHAT_IF, hours_for, returned, shelf, simulate, vmware_free
from app.facts import DELETED_TB, QUICK_MB_S, SHELF_TB, SLOW_MB_S, WRITTEN_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_shelf_is_twenty_on_every_step():
    assert all(abs(s.ledger.total - SHELF_TB) < 1e-9 for s in _act().values())


def test_the_five_steps_of_the_story():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[12, 0, 8], [8, 4, 8], [8, 1.84, 10.16], [8, 0, 12], [7, 1, 12]]


def test_deleting_never_changes_what_the_array_can_give_away_in_the_same_step():
    assert _rows("An ordinary Friday")[2] == _rows("Four terabytes are deleted")[2]
    for deleted in range(WRITTEN_TB + 1):
        assert shelf(deleted, 0)[2] == SHELF_TB - WRITTEN_TB and vmware_free(deleted) == SHELF_TB - WRITTEN_TB + deleted


def test_nothing_comes_back_that_vmware_still_counts_as_used():
    for deleted in (0, 1, 4, 8):
        for hours in (0, 1, 24, 1000):
            for speed in (SLOW_MB_S, QUICK_MB_S, None):
                back = returned(deleted, hours, speed)
                assert 0 <= back <= deleted and shelf(deleted, back)[2] <= vmware_free(deleted) + 1e-9


def test_the_background_way_is_never_faster_than_its_setting():
    assert returned(DELETED_TB, 24, SLOW_MB_S) == 2.16
    assert round(hours_for(DELETED_TB, SLOW_MB_S), 1) == 44.4
    assert returned(100, 10, SLOW_MB_S) == SLOW_MB_S * 36_000 / 1_000_000


def test_what_windows_deleted_reaches_neither_vmware_nor_the_plug_in():
    s = _act()["Monday: Windows deletes something"]
    looks = {k.region_id: k for k in s.looks}
    assert looks["vmware-book"].text == "12 TB free" and looks["plug-in"].text == "nothing to read"
    assert [n for n in s.lines if n.source == "windows-book"][0].moving is False


def test_the_schools_small_deletions_come_back_in_two_hours():
    assert 2 < hours_for(0.2, SLOW_MB_S) < 2.5


def test_the_panel_opens_on_the_story():
    key = "-".join(str(k.default) for k in WHAT_IF.knobs)
    assert [r.value for r in next(c for c in WHAT_IF.cells if c.key == key).ledger.rows] == _rows("A day later, left alone")
