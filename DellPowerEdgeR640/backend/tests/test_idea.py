"""The R640's one idea: the same sockets in half the height, paid for in slots."""

from app.engine import SERVERS, card_slots, rack_units, simulate
from app.machine import PROCESSORS, SLOTS_1U, SLOTS_2U, C


def test_the_servers_house_exactly_the_processors():
    assert SERVERS * C.sockets == PROCESSORS


def test_half_the_rack_is_saved():
    used, free = (r.value for r in rack_units().rows)
    assert used == free == rack_units().total / 2


def test_the_slots_lost_are_the_difference_between_the_two_machines():
    has, lost = (r.value for r in card_slots().rows)
    assert (has, lost, card_slots().total) == (60, 100, 160)
    assert lost == SERVERS * (SLOTS_2U - SLOTS_1U)


def test_the_fans_run_faster_under_load_than_at_idle():
    trace = {s.label: s for s in simulate()}
    assert trace["Full load through a thin box"].fan_percent > 2 * trace["Running"].fan_percent
