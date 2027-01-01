"""The control's one idea: the same picture from half the lamp, until something white needs all of it."""

from app.engine import ACT_PHASE, WHAT_IF, film_squares, simulate, squares
from app.facts import FILM, LAMP_MAX, SQUARES, WINDOW


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _cells(label, region):
    look = next(k for k in _act()[label].looks if k.region_id == region)
    return [c.tone for c in look.cells for _ in range(c.count)]


def test_all_the_light_the_lamp_could_give_is_the_total_on_every_step():
    assert all(s.ledger.total == LAMP_MAX == 100 for s in _act().values())


def test_the_film_is_what_the_facts_say():
    assert sum(map(len, FILM)) == SQUARES and film_squares() == 40
    row, first, last = WINDOW
    assert last - first + 1 == 5 and FILM[row][first:last + 1].count("X") == 2, "the window covers an average piece of the film"
    assert sum(squares(False)) / SQUARES == 20


def test_the_picture_is_the_same_with_and_without_the_control():
    off, on = "A dark film, without the control", "The same film, with the control"
    assert _cells(off, "picture") == _cells(on, "picture") and _cells(off, "shutters") != _cells(on, "shutters")
    assert _rows(off) == [20, 80, 0] and _rows(on) == [20, 30, 50]


def test_the_window_is_gray_first_and_then_costs_the_whole_saving():
    assert _rows("A small white window opens") == [21.5, 28.5, 50]
    assert _rows("The lamp has caught up") == [24, 76, 0]
    assert "on" not in _cells("A small white window opens", "picture")
    assert _cells("The lamp has caught up", "picture").count("on") == 5


def test_any_white_at_all_leaves_nothing_to_save():
    for c in WHAT_IF.cells:
        control, _, white = c.key.split("-")
        assert (c.ledger.rows[2].value > 0) == (control == "1" and white == "0")
