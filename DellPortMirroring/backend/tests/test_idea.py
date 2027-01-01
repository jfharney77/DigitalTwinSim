"""The one idea: a line has two directions and its copy has one way out."""

from app.engine import ACT_PHASE, ROOM, copy, missing_share, simulate
from app.facts import BUSY, FAST_PORT, LINE_GBPS, SAME_PORT


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_both_directions_are_the_total_on_every_step():
    assert all(s.ledger.total == ROOM == 20 for s in _act().values())


def test_the_five_hours():
    assert _rows("A quiet morning") == [6, 0, 14]
    assert _rows("Half full, and it just fits") == [10, 0, 10]
    assert _rows("The busy hour") == [10, 6, 4]
    assert _rows("Copy only one lane") == [8, 0, 12]
    assert _rows("A wider way out") == [16, 0, 4]


def test_more_than_a_third_of_the_busy_hour_is_missing():
    assert missing_share(copy(BUSY, BUSY, SAME_PORT)) == 0.375


def test_the_line_itself_never_loses_anything():
    for s in _act().values():
        assert next(r.value for r in s.readouts if r.label == "lost on the line itself") == "0 Gb/s"
        ends = {k.region_id: k for k in s.looks}
        assert ends["office"].tone == ends["servers"].tone == "second"


def test_nothing_is_missing_up_to_half_load_and_something_is_from_there_on():
    for load in range(1, LINE_GBPS + 1):
        assert (copy(load, load, SAME_PORT)[1] > 0) == (2 * load > SAME_PORT)


def test_one_direction_never_loses_anything_at_the_same_speed_and_25_takes_both():
    for load in range(LINE_GBPS + 1):
        assert copy(load, load, SAME_PORT, "rx")[1] == 0 == copy(load, load, FAST_PORT)[1]
