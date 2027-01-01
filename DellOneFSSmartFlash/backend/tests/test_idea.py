"""The one idea: the flash holds only what the memory has dropped, so it starts empty and outlives a restart."""

from app.engine import ACT_PHASE, WHAT_IF, answered, average_ms, kept, simulate
from app.facts import BLOCK_KB, DISK_MS, READS, ROW_BLOCKS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_a_hundred_reads_are_the_total_on_every_step():
    assert all(s.ledger.total == READS for s in _act().values())


def test_new_it_changes_nothing():
    assert _rows("Switched on, and empty") == _rows("A node without it") == [20, 0, 80]
    assert average_ms(answered(0)) == 4.02


def test_the_figures_of_the_story():
    assert _rows("After some days of ordinary work") == [20, 60, 20] and average_ms((20, 60, 20)) == 1.14
    assert _rows("The node has just restarted") == [0, 60, 40] and average_ms((0, 60, 40)) == 2.12
    assert average_ms(answered(0, restarted=True)) == DISK_MS
    assert 3.5 < 4.02 / 1.14 < 3.6


def test_nothing_reaches_the_flash_that_was_not_in_memory():
    assert kept(1) and not kept(1, was_in_memory=False)


def test_a_long_row_never_lands_in_the_basket():
    assert ROW_BLOCKS * BLOCK_KB == 128
    assert not kept(ROW_BLOCKS, times_read=9) and kept(ROW_BLOCKS - 1, times_read=2) and not kept(ROW_BLOCKS - 1)
    assert answered(1, rows=True) == (0, 0, READS)


def test_a_restart_empties_the_table_and_not_the_basket():
    before, after = answered(1), answered(1, restarted=True)
    assert after[0] == 0 and after[1] == before[1] and after[2] == before[2] + before[0]


def test_the_disks_make_up_most_of_every_wait():
    for cell in WHAT_IF.cells:
        memory, flash, disk = (int(r.value) for r in cell.ledger.rows)
        assert disk * DISK_MS / READS > 0.5 * average_ms((memory, flash, disk))
