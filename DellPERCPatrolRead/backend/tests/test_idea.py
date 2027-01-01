"""The one idea: the same bad spot is a small job while every disk is well, and a loss after one has died."""

from itertools import product

from app.engine import ACT_PHASE, DEAD, RAID, SPOT_DAYS, SPOT_PLACES, fate, oldest, simulate, unknown
from app.facts import BUSY_ROWS, DISKS, ROWS, SPOTS, WALK_EVERY_DAYS

EVERY = (None, 365, 182, 30, 7)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_twelve_spots_in_every_case():
    assert all(sum(fate(e, r, d)) == SPOTS == 12 for e, r, d in product(EVERY, RAID.values(), (0, 1, 2)))


def test_the_five_steps_of_the_story():
    assert _rows("Three years in which nobody looks") == [0, 12, 0]
    assert _rows("One disk dies, and every row is needed") == [0, 0, 12]
    assert _rows("The same three years, with a walk every week") == [11, 1, 0]
    assert _rows("The same dead disk, and one spot lost") == [11, 0, 1]
    assert _rows("The last one takes another disk") == [12, 0, 0]


def test_nothing_is_lost_while_no_disk_has_died():
    assert all(fate(e, r, 0)[2] == 0 for e, r in product(EVERY, RAID.values()))


def test_after_a_walk_no_unknown_spot_is_older_than_the_time_between_walks():
    assert all(oldest(unknown(e)) < e for e in EVERY if e)
    assert oldest(unknown(None)) > 2 * 365 and WALK_EVERY_DAYS == 7


def test_with_raid_5_and_a_dead_disk_every_spot_not_found_before_is_lost():
    assert all(fate(e, RAID["RAID 5"], 1)[2] == unknown(e) for e in EVERY)
    assert all(fate(e, RAID["RAID 6"], 1)[2] == 0 for e in EVERY)


def test_the_map_puts_each_spot_in_the_dust_in_a_row_of_its_own_and_none_on_the_dead_disk():
    rows, disks = zip(*SPOT_PLACES)
    assert len(SPOT_PLACES) == len(set(rows)) == len(SPOT_DAYS) == SPOTS
    assert min(rows) >= BUSY_ROWS and max(rows) < ROWS and DEAD not in disks and set(disks) == set(range(DISKS)) - {DEAD}
