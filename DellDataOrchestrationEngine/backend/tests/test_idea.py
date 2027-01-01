"""The loop's one idea: people see what the program doubts, and never what it is sure and wrong about."""

from app.engine import ACT_PHASE, after_scales, draw, hours, simulate, wrong_share
from app.facts import FIRST, LOT, NEW_CAMERA, PICTURES, SECOND


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(label, region):
    return next(k for k in _act()[label].looks if k.region_id == region)


def test_every_picture_is_counted_once_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [
        [0, 10_000, 0], [5_700, 4_000, 300], [8_050, 1_800, 150], [8_050, 1_800, 150], [6_500, 1_900, 1_600], [6_299, 2_150, 1_551]]
    assert all(s.ledger.total == PICTURES for s in _act().values())


def test_the_peoples_hours_come_from_what_they_see_and_nothing_else():
    assert [round(hours(n), 1) for n in (10_000, 4_000, 1_800, 1_900)] == [27.8, 11.1, 5.0, 5.3]
    for label, s in _act().items():
        assert _look(label, "people").text == f"{hours(s.ledger.rows[1].value):.1f} hours"


def test_a_program_that_loses_on_the_scales_changes_nothing():
    assert after_scales(SECOND, FIRST, new_wins=False) == SECOND
    assert _rows("A third one loses, and nothing changes") == _rows("The second program needs less help")


def test_the_new_camera_hides_from_the_queue():
    assert round(wrong_share(SECOND) * 100, 1) == 1.8 and round(wrong_share(NEW_CAMERA) * 100, 1) == 19.8
    assert NEW_CAMERA[1] - SECOND[1] == 100 and NEW_CAMERA[2] - SECOND[2] == 1_450


def test_only_the_lot_brings_a_sure_mistake_to_a_person():
    for label, s in _act().items():
        from_store = [n for n in s.lines if n.source == "store"]
        assert bool(from_store) == (label == "Two hundred and fifty by lot")
    assert draw(NEW_CAMERA, 0) == (NEW_CAMERA, 0)


def test_the_lot_finds_ten_times_as_many_as_in_a_normal_week():
    assert draw(NEW_CAMERA, LOT)[1] == 49 and draw(SECOND, LOT)[1] == 5
    assert round(LOT * 10 / 60) == 42
