"""The SP325's one idea: it lies where the laptop is, so a seat decides who is heard."""

from math import hypot

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, END, LEASH_M, MID, PLACES, answer, count, disc_at, far, seat_at, simulate
from app.facts import CABLE_M, LAPTOP_FROM_EDGE_M, SEATS_A_SIDE, TABLE_DEPTH_M


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_ten_seats_on_every_step():
    assert all(s.ledger.total == 10 for s in _act().values())


def test_the_speakerphone_is_never_further_from_the_laptop_than_its_cable():
    across = TABLE_DEPTH_M / 2 - LAPTOP_FROM_EDGE_M
    for n in range(2, 8):
        for i in range(n):
            assert hypot(disc_at(seat_at(i), n) - seat_at(i), across) <= CABLE_M + 1e-9
    assert round(LEASH_M, 2) == 0.69


def test_the_end_seat_loses_two_and_the_middle_seat_nobody():
    assert _rows("The laptop sits at the end") == [6, 2, 2]
    assert _rows("Two people change seats") == [6, 4, 0]
    assert round(far(disc_at(END, SEATS_A_SIDE), 4), 1) == 3.0 and round(far(MID, 4), 2) == 1.97


def test_a_battery_means_nothing_to_the_wired_one():
    assert _rows("The cable again, any day of the week") == _rows("The wireless one doesn't care") == _rows("Two people change seats")
    assert _rows("Nobody charged it") == [0, 0, 10] == list(count(None))


def test_at_a_small_table_any_seat_will_do_and_at_a_very_long_one_none():
    assert all(answer(n, p, "wired")[2] == 0 for n in (2, 3, 4) for p in PLACES)
    assert answer(5, "end", "wired")[2] == 2 and answer(5, "next", "wired")[2] == 0
    assert answer(6, "mid", "wired")[2] == 0 and answer(7, "mid", "wired")[2] == answer(7, "end", "wireless")[2] == 4
    assert answer(7, "end", "wired")[2] == 6


def test_the_chairs_are_drawn_where_they_stand():
    x = {r.id: r.x + r.w / 2 for r in ANATOMY.regions}
    assert abs(x["disc-end"] - x["laptop-end"] - 20 * LEASH_M) < 0.02 and x["laptop-mid"] == x["top-3"] == x["disc-mid"]
