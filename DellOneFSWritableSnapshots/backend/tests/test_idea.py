"""The writable snapshot's one idea: only changes are stored, and the old state stays until the last one has gone."""

from app.engine import ACT_PHASE, WHAT_IF, on_disks, seen, simulate
from app.facts import COPY_BLOCKS, FILE_BLOCKS, FOLDER_TB, OWN_SHARE, TESTERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_testers_see_100_tb_on_every_step():
    assert all(s.ledger.total == TESTERS * FOLDER_TB == 100 for s in _act().values())


def test_a_hundred_are_seen_and_three_exist():
    assert _rows("Each has changed 3%") == [0, 3, 97]
    assert sum(on_disks(TESTERS, OWN_SHARE, 0)) == 13 and sum(on_disks(TESTERS, 0, 0, copies=True)) == 110


def test_nothing_that_a_tester_writes_reaches_the_original():
    assert all(on_disks(TESTERS, own, r)[0] == FOLDER_TB for own in (0, 0.5, 1) for r in (0, 1))


def test_the_disks_never_get_emptier_because_a_tester_writes():
    for rewritten in (0, 0.5, 1):
        sums = [sum(on_disks(TESTERS, n / 100, rewritten)) for n in range(101)]
        assert sums == sorted(sums)


def test_the_old_state_stays_locked_while_a_folder_is_there_and_grows_into_a_copy():
    for label in ("Ten folders that are empty", "Each has changed 3%", "Weeks later, and nobody has tidied up"):
        keys = next(k for k in _act()[label].looks if k.region_id == "keys")
        assert sum(c.count for c in keys.cells) == TESTERS
    assert sum(on_disks(TESTERS, OWN_SHARE, 1)) == 23 and sum(on_disks(0, 0, 1)) == FOLDER_TB


def test_for_one_tester_and_a_long_time_a_real_copy_is_smaller():
    assert sum(on_disks(1, OWN_SHARE, 1)) == 20.3 > sum(on_disks(1, 0, 0, copies=True)) == 20
    worse = {c.key for c in WHAT_IF.cells if "which is less" in c.headline}
    assert "0-2-2" in worse and "3-2-2" not in worse


def test_dells_example_stores_five_blocks_of_18019():
    assert COPY_BLOCKS / FILE_BLOCKS < 0.0003
