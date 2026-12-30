"""The XR8610t's one idea: twice the servers in the box, for two of every three card slots in a sled."""

from app.engine import ACT_PHASE, FILLINGS, FLAT, MIXED, TALL, places_used, simulate, slots
from app.facts import CORES, PLACES, SLED_PLACES, SLED_SLOTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _said(label, what):
    return int(next(r.value for r in _act()[label].readouts if r.label == what))


def test_four_places_on_every_step_and_a_tall_sled_counts_twice():
    assert all(s.ledger.total == PLACES == 4 for s in _act().values())
    assert SLED_PLACES == {"flat": 1, "tall": 2}
    assert all(places_used(f) <= PLACES for _, f in FILLINGS)
    assert places_used(TALL) == places_used(FLAT) == places_used(MIXED) == PLACES


def test_slots_are_counted_from_the_sleds():
    assert (slots(TALL), slots(FLAT), slots(MIXED)) == (6, 4, 5)
    assert _said("Two tall sleds", "card slots at work") == 6
    assert _said("Four flat sleds", "card slots at work") == 4


def test_a_fault_costs_half_or_a_quarter():
    assert _rows("One of the two stops") == [2, 2, 0]
    assert _rows("One of the four stops") == [3, 1, 0]
    assert _said("One of the two stops", "cores at work") == CORES
    assert _said("One of the four stops", "cores at work") == 3 * CORES


def test_after_one_fault_both_boxes_have_three_slots():
    assert _said("One of the two stops", "card slots at work") == _said("One of the four stops", "card slots at work") == 3


def test_a_stopped_sled_leaves_the_others_as_they_were():
    before = {k.region_id: k.text for k in _act()["Four flat sleds"].looks if k.region_id.startswith("place-")}
    after = {k.region_id: k.text for k in _act()["One of the four stops"].looks if k.region_id.startswith("place-")}
    assert sum(before[p] != after[p] for p in before) == 1


def test_no_filling_has_both_the_most_servers_and_the_most_slots():
    full = [f for _, f in FILLINGS]
    most_servers, most_slots = max(map(len, full)), max(map(slots, full))
    assert not any(len(f) == most_servers and slots(f) == most_slots for f in full)


def test_no_number_of_flat_sleds_puts_three_cards_in_one_server():
    assert max(SLED_SLOTS[s] for s in FLAT) == 1 < 3 <= SLED_SLOTS["tall"]
