"""The one idea: the busiest fifth is left unpacked on purpose, and the forgotten data pays for it."""

from app.engine import ACT_PHASE, WHAT_IF, _answer, room, simulate, split
from app.facts import DATA_TB, MOST_OPEN


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_servers_always_see_a_hundred_terabytes():
    assert all(s.ledger.total == DATA_TB == 100 for s in _act().values())


def test_never_more_than_a_fifth_is_left_open():
    assert all(r.ledger.rows[0].value <= MOST_OPEN for r in [*_act().values(), *WHAT_IF.cells])
    assert split(60, 0)[0] == MOST_OPEN


def test_the_room_is_all_of_the_open_part_half_of_the_second_and_a_quarter_of_the_third():
    for s in _act().values():
        a, b, c = (r.value for r in s.ledger.rows)
        assert s.readouts[0].value == f"{a + b / 2 + c / 4:g} TB"


def test_the_story():
    assert _rows("Everything is packed as it comes in") == [0, 100, 0]
    assert _rows("The busiest fifth stays open") == [20, 80, 0] and room(20, 80, 0) == 60
    assert _rows("What nobody has touched for a month") == _rows("The books are closed again") == [20, 40, 40] and room(20, 40, 40) == 50
    assert _rows("The old books are opened") == [20, 70, 10] and room(20, 70, 10) == 57.5


def test_the_squares_on_the_map_are_the_terabytes():
    for s in _act().values():
        cells = {k.region_id: sum(c.count for c in k.cells if c.tone != "off") for k in s.looks if k.cells}
        assert cells["data"] == 200 and f"{cells['drives'] / 2:g} TB" == s.readouts[0].value


def test_two_quiet_terabytes_pay_for_one_open_one():
    for busy in (5, 10, 15, 20):
        assert room(*split(busy, 2 * busy)) == 50


def test_encrypted_data_takes_its_full_room():
    assert all("take 100 TB" in _answer(b, q, "encrypted")[1] for b in (0, 20) for q in (0, 80))
    assert len(WHAT_IF.cells) == 5 * 6 * 3
