"""The huddle monitor's one idea: enlarging the picture never brings a voice closer."""

from app.engine import ACT_PHASE, CHAIRS, CLOSER, LATE, MIDDLE, WHAT_IF, _answer, distance, heard, in_picture, simulate, tally
from app.facts import FRAMED, MIC_M, PEOPLE, WIDTH_DEG


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_eight_people_are_accounted_for_on_every_step():
    assert all(s.ledger.total == PEOPLE == 8 for s in _act().values())


def test_framing_changes_neither_who_is_seen_nor_who_is_heard():
    assert _rows("The last three take the far end") == _rows("The picture gets larger") == [5, 3, 0]


def test_zooming_never_makes_anybody_heard():
    for seats in (LATE, CLOSER, MIDDLE):
        both = [tally(seats, z)[0] for z in (1, 2, 3, 4)]
        assert both == sorted(both, reverse=True)


def test_nobody_beyond_three_metres_counts_as_heard_well():
    assert all(heard(c) == (distance(c) <= MIC_M) for c, *_ in CHAIRS)
    assert [c for c in LATE if not heard(c)] == ["left-5", "right-5", "head"]


def test_only_moving_chairs_brings_all_eight_into_range():
    assert _rows("The chairs move forward") == [8, 0, 0] and _rows("Now nobody may zoom") == [6, 0, 2]
    assert not in_picture("left-1", FRAMED) and in_picture("left-1")


def test_the_width_of_the_picture():
    assert round(WIDTH_DEG) == 113


def test_a_microphone_on_the_table_is_the_other_way_out():
    assert [r.value for r in _answer("loose", 2, "table")[0].rows] == [8, 0, 0]
    assert len(WHAT_IF.cells) == 3 * 4 * 2
