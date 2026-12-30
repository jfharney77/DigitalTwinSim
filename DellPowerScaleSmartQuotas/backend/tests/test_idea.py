"""SmartQuotas' one idea: every limit is kept, and the cluster is full."""

from app.engine import (ACT_PHASE, OTHERS, OTHERS_WHEN_FULL_GB, WHAT_IF, files_tb, on_disks, over_limit, simulate)
from app.facts import BOUGHT_TB, LIMIT_GB, PEOPLE, PROMISED_TB, PROTECTION, ROOM_FOR_FILES_TB, TEAM


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_promise_is_two_and_a_half_times_what_was_bought():
    assert PROMISED_TB == 500 and PROMISED_TB / BOUGHT_TB == 2.5


def test_the_five_steps_split_the_same_200():
    assert [_rows(k) for k in _act()] == [[0, 0, 200], [80, 20, 100], [120, 30, 50], [160, 40, 0], [112, 28, 60]]
    assert all(s.ledger.total == BOUGHT_TB for s in _act().values())


def test_protection_is_always_a_quarter_of_the_files():
    for s in _act().values():
        files, spare, _ = (r.value for r in s.ledger.rows)
        assert spare == files * PROTECTION


def test_nobody_is_over_the_limit_on_the_day_it_is_full():
    folders = [LIMIT_GB] * TEAM + [OTHERS_WHEN_FULL_GB] * OTHERS
    assert len(folders) == PEOPLE and over_limit(folders, LIMIT_GB) == 0
    assert abs(sum(folders) / 1000 - ROOM_FOR_FILES_TB) < 1e-9 and on_disks(files_tb(LIMIT_GB, OTHERS_WHEN_FULL_GB))[2] < 1e-9
    assert all({x.label: x.value for x in s.readouts}["people over their limit"] == "0" for s in _act().values())
    assert over_limit([LIMIT_GB + 1], LIMIT_GB) == 1


def test_covered_promises_can_never_overflow():
    limits = {str(i): int(o.split()[0]) for i, o in enumerate(WHAT_IF.knobs[0].options)}
    for cell in WHAT_IF.cells:
        if limits[cell.key.split("-")[0]] * PEOPLE / 1000 <= ROOM_FOR_FILES_TB:
            assert "still to be saved" not in cell.headline
    assert any("still to be saved" in c.headline for c in WHAT_IF.cells)


def test_a_colleague_still_sees_room_when_there_is_none():
    looks = {k.region_id: k.text for k in _act()["Full, and nobody over the limit"].looks}
    assert looks["folder-says"] == "378 GB" and looks["tank"] == "full"
