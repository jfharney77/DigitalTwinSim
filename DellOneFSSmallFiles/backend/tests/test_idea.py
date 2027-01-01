"""Small File Storage Efficiency's one idea: no file gets smaller, and there is more room."""

from app.engine import ACT_PHASE, CELL, CELL_2, DATA_GB, SPACE_GB, boxed, shelf, simulate
from app.facts import DATA_SLICES, SPARE_SLICES

SHARES = [g / 100 for g in range(0, 101, 5)]


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_disk_space_is_the_same_on_every_step():
    assert all(s.ledger.total == SPACE_GB == 720 for s in _act().values())
    assert all(abs(sum(shelf(g, s)) - SPACE_GB) < 1e-9 and min(shelf(g, s)) >= -1e-9 for g in SHARES for s in ("copies", "packed", "tidied"))


def test_packing_never_changes_the_files_themselves():
    assert all(shelf(g, "copies")[0] == shelf(g, "packed")[0] == shelf(g, "tidied")[0] for g in SHARES)
    assert _rows("Ten million small files have arrived") == [240, 480, 0, 0]
    assert _rows("A night later they are packed") == [240, 60, 0, 420]


def test_deleting_frees_nothing_until_the_holes_are_closed():
    assert all(shelf(g, "packed")[3] == shelf(0, "packed")[3] for g in SHARES)
    assert _rows("A quarter of them is deleted") == [180, 60, 60, 420]
    assert _rows("The holes are closed") == [180, 45, 0, 495]


def test_the_second_cluster_has_three_copies_again():
    assert _rows("The copy in another town isn't packed") == [180, 360, 0, 180]


def test_untidied_boxes_lose_against_copies_from_58_percent():
    worse = [g for g in range(101) if shelf(g / 100, "packed")[3] < shelf(g / 100, "copies")[3]]
    assert worse[0] == 59 and abs((1 - boxed(DATA_GB) / SPACE_GB) - 0.5833) < 1e-3


def test_eighty_percent_of_a_box_is_files_and_every_square_is_a_whole_one():
    assert DATA_SLICES / (DATA_SLICES + SPARE_SLICES) == 0.8
    for s in _act().values():
        for k in s.looks:
            if k.region_id == "disks":
                assert sum(c.count for c in k.cells) == SPACE_GB / CELL
        assert all(r.value % (CELL_2 if s.label.startswith("The copy") else CELL) == 0 for r in s.ledger.rows)
