"""The tablet's one idea: the same work takes longer in two hands."""

from app.engine import ACT_PHASE, STORY, WHAT_IF, done, simulate, speed
from app.facts import FACTOR, PHOTOS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _look(label, region):
    return next(k for k in _act()[label].looks if k.region_id == region)


def test_done_and_left_make_the_job_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[0, 0, 300], [100, 0, 200], [100, 100, 100], [150, 100, 50], [200, 100, 0]]
    assert all(s.ledger.total == PHOTOS for s in _act().values())


def test_the_speed_depends_on_the_place_and_on_nothing_else():
    assert speed("table") == 150 and speed("hands") == 100
    assert round(1 - speed("hands") / speed("table"), 3) == 0.333


def test_the_factor_is_not_above_dells_best_case():
    assert FACTOR <= 1.51


def test_two_hours_on_the_table_three_in_the_hands_and_two_twenty_mixed():
    assert done(120, [("table", 999)]) == PHOTOS > done(119, [("table", 999)])
    assert done(180, [("hands", 999)]) == PHOTOS > done(179, [("hands", 999)])
    assert round(done(140, STORY), 6) == PHOTOS > done(139, STORY)


def test_the_keyboard_changes_nothing():
    assert {_look(label, "keyboard").text for label in _act()} == {"no effect"}


def test_in_the_hands_it_is_never_the_louder_of_the_two():
    assert _look("An hour in two hands", "noise").fill < _look("Back on its leg", "noise").fill


def test_the_chart_is_lower_in_the_hands():
    cells = [c.tone for c in _look("Finished after two hours and twenty minutes", "speed").cells for _ in range(c.count)]
    top, middle = cells[:18], cells[18:36]
    assert top[:4] == ["on"] * 4 and top[4:10] == ["off"] * 6 and top[10:14] == ["on"] * 4 and top[14:] == ["off"] * 4
    assert middle[4:10] == ["second"] * 6


def test_a_small_job_never_shows_the_difference():
    small = [c for c in WHAT_IF.cells if c.key.endswith("-0")]
    assert all(c.ledger.rows[-1].value == 0 for c in small)
