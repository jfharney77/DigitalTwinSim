"""The one idea: a counter saves nine ports out of ten, and it can't hear who is calling."""

from itertools import product

from app.engine import ACT_PHASE, let_in, second, simulate
from app.facts import EXAMPLE_LIMIT, PORTS, QUESTIONS, STORM

LIMITS = (None, 5, 100, 1000, 10_000, 100_000)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_honest_question_is_counted_once():
    for limit, storm, honest in product(LIMITS, (0, STORM), (10, 100, 2000)):
        assert sum(second(limit, storm, honest)[:3]) == honest * PORTS


def test_the_five_steps_of_the_story():
    assert _rows("A quiet second") == [100, 0, 0]
    assert _rows("Somebody plugs in the wrong cable") == [0, 100, 0]
    assert _rows("The counter lets a thousand through") == [90, 0, 10]
    assert _rows("No storm, and the number is too low") == [50, 0, 50]
    assert _rows("Back at a thousand") == [100, 0, 0]


def test_no_port_lets_in_more_than_its_limit():
    for limit, storm, honest in product(LIMITS[1:], (0, STORM), (10, 100, 2000)):
        assert sum(let_in(honest, storm, limit)) <= limit + 1e-9


def test_a_storm_at_one_port_costs_no_other_port_a_question():
    assert second(EXAMPLE_LIMIT, STORM)[0] == QUESTIONS * (PORTS - 1) == 90
    assert second(EXAMPLE_LIMIT, STORM)[3] == 1000


def test_the_counter_takes_the_same_share_of_honest_and_repeated_calls():
    honest, storm = let_in(400_000, 600_000, 1000)
    assert (honest, storm) == (400, 600)


def test_the_wrong_cable_is_still_in_when_the_storm_is_held():
    step = _act()["The counter lets a thousand through"]
    assert next(k.text for k in step.looks if k.region_id == "wrong-cable") == "still in"
