"""Data Domain Virtual Edition's one idea: the list is full before the shelves are."""

from app.engine import ACT_PHASE, WHAT_IF, can_save, list_tb, pieces_tb, simulate
from app.facts import DISK_TB, LICENSED_TB, LIST_SHARE, PLANNED_SQUEEZE, PLANNED_TB, SQUEEZE


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(s):
    return [r.value for r in s.ledger.rows]


def test_the_disks_add_to_15_on_every_step():
    assert [_rows(s) for s in _act()] == [[2, 8, 5], [8, 2, 5], [10, 0, 5], [10, 5, 0], [8, 7, 0]]
    assert all(s.ledger.total == 15 for s in _act())


def test_the_list_follows_what_was_saved_and_the_shelves_what_is_left():
    assert list_tb(1000) == 10 and LIST_SHARE == 0.01
    assert pieces_tb(1000, 20) == 50 and pieces_tb(1000, 10) == 100


def test_at_the_planned_squeeze_both_are_full_on_the_same_day():
    most = can_save(PLANNED_TB, PLANNED_SQUEEZE)
    assert list_tb(most) == PLANNED_TB and pieces_tb(most, PLANNED_SQUEEZE) == LICENSED_TB
    assert can_save(PLANNED_TB, SQUEEZE) == most, "a better squeeze lets no more in while the list is as small"


def test_no_backup_is_taken_without_room_for_its_cards():
    for s in _act():
        reading = {k.region_id: k.text for k in s.looks}["software"]
        assert (reading == "refuses") == (_rows(s)[1] == 0), s.label


def test_the_cells_are_whole_disks_and_agree_with_the_ledger():
    for s in _act():
        cells = {k.region_id: [c.count for c in k.cells] for k in s.looks}["cabinet"]
        assert cells == [v / DISK_TB for v in _rows(s) if v], s.label


def test_the_panel_turns_where_the_squeeze_meets_the_disks():
    squeeze, disks = ([int(o.split()[0]) for o in k.options] for k in WHAT_IF.knobs)
    for c in WHAT_IF.cells:
        i, j = map(int, c.key.split("-"))
        want = "good" if squeeze[i] == disks[j] else "warn" if squeeze[i] > disks[j] else "second"
        assert c.tone == want, c.headline
