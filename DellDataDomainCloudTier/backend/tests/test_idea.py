"""Cloud Tier's one idea: only what nothing at home needs comes free, and the cloud needs all of it."""

from app.engine import (ACT_PHASE, ALL, EXPIRED, NEW, OLD, WANTED, WHAT_IF, blocks, held_in_cloud, needed, simulate)
from app.facts import BOX_TB, OLD_NEED_TB, SHARED_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _cloud(label):
    return {x.label: x.value for x in _act()[label].readouts}["paid for in the cloud"]


def test_the_five_steps():
    assert [_rows(k) for k in _act()] == [[100, 0, 0], [85, 15, 0], [85, 0, 15], [86, 0, 14], [86, 0, 14]]
    assert [_cloud(k) for k in _act()] == ["0 TB", "60 TB", "60 TB", "60 TB", "57 TB"]
    assert all(s.ledger.total == BOX_TB for s in _act().values())


def test_the_sets_are_the_story():
    assert needed(NEW, OLD) == ALL and len(OLD) == OLD_NEED_TB and len(NEW & OLD) == SHARED_TB and len(OLD - NEW) == 15
    assert WANTED <= OLD and len(WANTED - NEW) == 1 and len(WANTED) == 16


def test_moving_alone_frees_nothing():
    assert _rows("The old backups go up")[2] == 0 and _rows("The clean-up runs")[2] == 15
    for c in WHAT_IF.cells:
        if c.key.endswith("-0"):
            assert c.ledger.rows[2].value == 0


def test_with_nothing_shared_all_of_it_comes_free():
    for i, size in enumerate((20, 40, 60, 80)):
        cell = next(c for c in WHAT_IF.cells if c.key == f"{i}-0-1")
        assert cell.ledger.rows[2].value == size


def test_the_cloud_never_holds_less_than_the_living_backups_need():
    alive = OLD - EXPIRED
    held = held_in_cloud(OLD, alive)
    assert alive <= held <= OLD and len(held) == 57 and len(EXPIRED) == 12
    assert held_in_cloud(OLD, OLD) == OLD and held_in_cloud(OLD, frozenset()) == frozenset()
    assert sum(1 for b in blocks(OLD) if not b & alive) == 1


def test_forty_five_are_paid_for_twice():
    looks = {k.region_id: k.text for k in _act()["The clean-up runs"].looks}
    assert looks["twice"] == "45 TB" and len(NEW) + len(OLD) == 145


def test_every_grid_shows_every_piece():
    for s in _act().values():
        cells = {k.region_id: sum(c.count for c in k.cells) for k in s.looks if k.cells}
        assert cells == {"home": 100, "cloud": 60}
