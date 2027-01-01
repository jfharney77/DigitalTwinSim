"""The 500T's one idea: no slot is reserved for new writes, because they lie in memory with a battery."""

import pytest

from app.engine import ACT_PHASE, data_slots, front, raw_tb, simulate
from app.facts import CACHE_DRIVES_1200T, RESERVED, SHELF_SLOTS, SHELVES, SLOTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_25_slots_on_every_step():
    assert all(s.ledger.total == SLOTS == 25 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert _rows("The 1200T with its first 12 drives") == [12, 4, 9]
    assert _rows("The 1200T filled up") == [21, 4, 0]
    assert _rows("The 500T with the same 12 drives") == [12, 0, 13]
    for label in ("The 500T filled up", "The power fails", "More speed is needed"):
        assert _rows(label) == [25, 0, 0]


@pytest.mark.parametrize("drives", range(0, 60))
def test_the_500t_never_reserves_a_slot_and_the_1200t_always_does(drives):
    assert front("500T", drives)[1] == 0 and front("1200T", drives)[1] == 4
    assert sum(front("500T", drives)) == sum(front("1200T", drives)) == SLOTS


def test_the_1200t_fills_only_two_of_its_four_reserved_slots():
    cells = next(k for k in _act()["The 1200T filled up"].looks if k.region_id == "big-reserved").cells
    assert [(c.tone, c.count) for c in cells] == [("off", RESERVED["1200T"] - CACHE_DRIVES_1200T), ("second", 2)]


def test_a_write_lies_in_both_memories():
    lines = {(n.source, n.target) for n in _act()["The 500T filled up"].lines}
    assert lines == {("small-host", "memory-a"), ("memory-a", "memory-b")}


def test_terabytes_are_drives_times_the_biggest_size():
    assert (raw_tb(12), raw_tb(21), raw_tb(25)) == (184.32, 322.56, 384.0)
    assert round(raw_tb(25) - raw_tb(21), 2) == 61.44 and raw_tb(12, 7.68) == 92.16


def test_97_drives_against_93():
    assert [data_slots(m) + SHELVES * SHELF_SLOTS for m in ("500T", "1200T")] == [97, 93]
