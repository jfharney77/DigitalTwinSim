"""System Erase's one idea: a disk that forgets its key is erased in seconds, and for good."""

import pytest

from app.engine import ACT_PHASE, FULL, WHAT_IF, key_seconds, overwritten, simulate, state, write_seconds
from app.facts import DISK_TB, DISKS, KEYED


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_hundred_terabytes_stay_a_hundred():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[100, 0, 0], [100, 0, 0], [10, 90, 0], [9.94, 90, 0.06], [0, 90, 10], [0, 90, 10]]
    assert all(s.ledger.total == pytest.approx(DISKS * DISK_TB) for s in _act())


def test_size_costs_time_only_without_a_key():
    sizes = (1, 4, 10, 20, 100)
    assert len({key_seconds(s) for s in sizes}) == 1
    assert [write_seconds(s) for s in sizes] == [5_000 * s for s in sizes]
    assert round(FULL / 3600, 1) == 13.9 and round(FULL * DISKS / 86400, 1) == 5.8


def test_nothing_becomes_readable_again():
    for keyed in range(DISKS + 1):
        readable = [state(keyed, DISK_TB, t)[0] for t in range(-1, int(FULL) + 2000, 977)]
        assert readable == sorted(readable, reverse=True)
        assert readable[-1] == 0


def test_after_five_minutes_only_the_old_disk_has_anything_left():
    assert overwritten(DISK_TB, 300) == 0.06
    assert state(KEYED, DISK_TB, 300) == (9.94, 90, 0.06)


def test_a_disk_that_lost_its_key_is_as_full_as_before():
    step = _act()[2]
    looks = {k.region_id: k for k in step.looks}
    assert all(sum(c.count for c in looks[f"disk-{i}"].cells) == 30 for i in range(1, DISKS + 1))
    assert {n.source for n in step.lines} == {"disk-10"}


def test_the_panel_stops_while_a_key_server_is_on():
    on = [c for c in WHAT_IF.cells if c.key.startswith("3-")]
    assert on and all(c.ledger.rows[0].value == c.ledger.total and "key server" in c.headline for c in on)
