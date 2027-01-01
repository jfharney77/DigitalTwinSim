"""The Creator Edition Desktop's one idea: one pool, and no second box when it is too small."""

from app.engine import ACT_PHASE, WHAT_IF, boxes_needed, fill, room_for_model, simulate, weights
from app.facts import BIG_SHARE_GB, FILM_GB, LARGE_B, LEAVE_GB, MEMORY_GB, PROGRAMS_GB, SMALL_B, TOO_LARGE_B


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_one_box_is_the_total_on_every_step():
    assert all(s.ledger.total == MEMORY_GB == 128 for s in _act())


def test_the_story_in_numbers():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 24, 104], [60, 24, 44], [100, 24, 4], [60, 64, 4], [0, 64, 64], [100, 24, 4]]


def test_when_programs_grow_the_model_has_to_shrink():
    room = room_for_model(PROGRAMS_GB + FILM_GB)
    assert weights(SMALL_B) <= room < weights(LARGE_B)


def test_a_model_above_the_memory_is_refused_at_every_setting():
    assert all(fill(m, p)[0] == 0 for m in range(MEMORY_GB + 1, 300) for p in range(0, 100, 4))
    assert weights(TOO_LARGE_B) - MEMORY_GB == 22


def test_the_largest_model_reaches_past_the_share_kept_for_graphics_and_still_fits():
    outside = weights(LARGE_B) - BIG_SHARE_GB
    assert outside == 4 and outside + PROGRAMS_GB <= MEMORY_GB - BIG_SHARE_GB
    assert MEMORY_GB - BIG_SHARE_GB >= LEAVE_GB


def test_two_sisters_hold_what_one_box_refuses():
    assert boxes_needed(weights(LARGE_B)) == 1 and boxes_needed(weights(TOO_LARGE_B)) == 2 and boxes_needed(250) == 0


def test_the_panel_says_refused_exactly_when_it_is():
    for c in WHAT_IF.cells:
        assert c.headline.startswith("Refused") == (c.ledger.rows[0].value == 0)
