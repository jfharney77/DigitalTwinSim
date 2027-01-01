"""The 7875's one idea: the smallest processor lights every slot the largest one does."""

from inspect import signature

from app.engine import ACT_PHASE, WHAT_IF, cards_allowed, lanes, simulate, work
from app.facts import ALL_LANES, DRIVE_LANES, DRIVES, LARGE, PROCESSORS, SLOTS, SMALL


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_total_comes_from_the_slot_list():
    assert ALL_LANES == sum(SLOTS.values()) + DRIVES * DRIVE_LANES == 16 + 16 + 8 + 8 + 8 + 4 + 4 * 4 == 76
    assert all(s.ledger.total == 76 for s in _act().values())


def test_changing_the_processor_changes_no_lane():
    assert _rows("Three more drives") == _rows("Eight times the cores, the same slots") == [48, 16, 12]
    assert not {"processor", "name", "cores"} & set(signature(lanes).parameters)
    by_build = {}
    for c in WHAT_IF.cells:
        by_build.setdefault(c.key.split("-", 1)[1], set()).add(tuple(r.value for r in c.ledger.rows))
    assert all(len(v) == 1 for v in by_build.values())


def test_nothing_is_added_to_the_price_until_the_swap():
    added = [next(r.value for r in s.readouts if r.label.startswith("added")) for s in _act().values()]
    assert added[:4] == ["$0"] * 4 and added[4:] == ["$10,460"] * 2


def test_the_case_takes_two_cards_of_300_watts_and_not_two_of_500():
    assert cards_allowed(2, 300) and cards_allowed(1, 500) and not cards_allowed(2, 500) and not cards_allowed(3, 300)


def test_the_large_processor_does_more_work():
    assert PROCESSORS[LARGE][0] == 8 * PROCESSORS[SMALL][0] and round(work(LARGE) / work(SMALL), 1) == 4.3
