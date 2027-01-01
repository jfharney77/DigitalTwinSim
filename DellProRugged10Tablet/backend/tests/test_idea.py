"""The Pro Rugged 10's one idea: in the rain it can do what is in its bay."""

from itertools import product

from app.engine import ACT_PHASE, WHAT_IF, cost, share, simulate
from app.facts import WEEK

CHOICES = ["blank", "scanner", "network", "headset"]


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_week_is_a_hundred_tasks_on_every_step():
    assert all(s.ledger.total == WEEK == 100 for s in _act().values())


def test_the_story_in_numbers():
    assert _rows("Ordered with the blank") == [0, 40, 60]
    assert _rows("Ordered with the scanner") == [60, 40, 0]
    assert _rows("The same tablet, and it rains") == [60, 0, 40]
    assert _rows("A second tablet is bought") == [85, 0, 15]
    assert _rows("The sun is back") == [85, 15, 0]


def test_no_adapter_works_in_the_rain_and_weather_never_touches_the_bay():
    for a, b in product(CHOICES, CHOICES):
        assert share([a, b], True)[1] == 0
        assert share([a, b], True)[0] == share([a, b], False)[0]


def test_a_bay_never_holds_more_than_one_module():
    for s in simulate():
        for bay in ("bay", "bay-2"):
            assert sum(n.target == bay for n in s.lines) <= 1


def test_even_two_tablets_do_not_finish_a_wet_week():
    wet = [c for c in WHAT_IF.cells if c.key.endswith("-1")]
    assert wet and all(c.ledger.rows[2].value > 0 for c in wet)


def test_two_tablets_cost_twice_one():
    assert cost(2) == 6268.18
