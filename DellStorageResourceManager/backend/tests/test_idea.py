"""The one idea: what was handed out and what is used are two numbers, and it takes both ends to see it."""

import pytest

from app.engine import (ACT_PHASE, AFTER_BILLS, AFTER_TAKING, AT_FIRST, QUIET_VOLUMES, bill, disks, handed_out, less, simulate, written)
from app.facts import DISKS, QUIET


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_rows_are_the_story():
    rows = [[r.value for r in s.ledger.rows] for s in _act().values()]
    assert rows == [[200, 100, 0, 700], [200, 100, 300, 400], [200, 160, 240, 400], [200, 300, 100, 400], [200, 280, 120, 400]]
    assert all(sum(r) == DISKS for r in rows)


def test_asking_the_servers_changes_nothing_on_the_disks():
    assert disks(AT_FIRST, False)[:2] == disks(AT_FIRST, True)[:2]
    assert handed_out(AT_FIRST) == 700 and written(AT_FIRST) == 400


def test_the_map_has_a_square_for_every_ten_terabytes():
    for s in _act().values():
        cells = next(k.cells for k in s.looks if k.region_id == "arrays")
        assert sum(c.count for c in cells) == 100


def test_volumes_go_back_only_after_a_person_said_yes():
    said = {k.region_id: k.text for k in _act()["The quiet volumes are taken back"].looks}
    assert said["person"] == "said yes" and sum(QUIET_VOLUMES.values()) == QUIET[3][0] == 60


def test_only_empty_space_can_be_taken_back():
    with pytest.raises(AssertionError):
        less(AT_FIRST, {"finance": 81})
    assert written(AFTER_BILLS) == written(AFTER_TAKING) == 400


def test_an_empty_terabyte_costs_as_much_as_a_full_one():
    assert bill(260) == bill(150) + bill(110) == 5200
