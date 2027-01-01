"""The one idea: a supply that isn't like its neighbour gives nothing, however strong it is."""

from itertools import product

from app.engine import ACT_PHASE, pull_the_left, shares, simulate, survives
from app.facts import DRAW, FITTED, SPARE

RATINGS = (800, 1100, 1400, 2400)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_server_needs_the_same_on_every_step():
    assert all(s.ledger.total == DRAW == 900 for s in _act().values())
    for left, right, draw in product((None, *RATINGS), (None, *RATINGS), (500, 900, 1100)):
        assert sum(shares(left, right, draw)) == draw


def test_the_five_steps_of_the_story():
    assert _rows("Two alike share the work") == [450, 450, 0]
    assert _rows("The right one dies") == [900, 0, 0]
    assert _rows("The stronger spare goes in, and turns off") == [900, 0, 0]
    assert _rows("The old one comes out, to make a pair") == [0, 0, 900]
    assert _rows("The right spare arrives") == [450, 450, 0]


def test_two_unlike_supplies_never_share():
    for left, right in product(RATINGS, RATINGS):
        a, b, _ = shares(left, right)
        assert (a > 0 and b > 0) == (left == right)


def test_the_size_of_a_refused_supply_changes_nothing():
    misfits = [r for r in RATINGS if r != FITTED]
    assert len({shares(FITTED, r) for r in misfits}) == 1
    assert not any(survives(FITTED, r) for r in misfits)


def test_from_a_small_pair_to_a_large_one_leads_through_a_dark_server():
    assert pull_the_left(FITTED, SPARE) == (0, 0, DRAW)
    assert pull_the_left(FITTED, FITTED) == (0, DRAW, 0)
    assert survives(SPARE, SPARE)


def test_the_loads_in_percent_that_the_prose_gives():
    assert [round(100 * w / r) for w, r in ((450, FITTED), (900, FITTED), (900, SPARE))] == [41, 82, 64]
