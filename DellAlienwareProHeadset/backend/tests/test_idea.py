"""The headset's one idea: it listens to one side, so everything has to come from that side."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, evening, simulate
from app.facts import CALLS, GAME, LOST_A_TURN, SOUNDS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows():
    return [[r.value for r in s.ledger.rows] for s in _act()]


def test_twenty_sounds_on_every_step_and_a_square_for_each():
    assert all(sum(r) == SOUNDS == 20 for r in _rows())
    for s in _act():
        cells = next(k for k in s.looks if k.region_id == "count").cells
        assert sum(c.count for c in cells) == SOUNDS


def test_the_numbers_of_the_story():
    assert _rows() == [[17, 3, 0], [17, 0, 3], [13, 1, 6], [17, 3, 0], [17, 0, 3], [17, 3, 0]]


def test_the_two_radios_are_never_on_together_on_this_headset():
    for s in _act()[:-1]:
        state = {k.region_id: k.text for k in s.looks}
        assert {state["fast-radio"], state["blue-radio"]} == {"on", "off"}, s.label
        assert not {("source", "fast-radio"), ("phone", "blue-radio")} <= {(n.source, n.target) for n in s.lines}


def test_noise_cancelling_never_touches_the_game():
    for phone in ("table", "headset", "pc"):
        for turns in range(CALLS + 1):
            assert evening(True, phone, turns)[0] == evening(False, phone, turns)[0] == GAME - LOST_A_TURN * turns


def test_through_the_pc_noise_cancelling_makes_no_difference_to_the_calls():
    assert evening(True, "pc", 0) == evening(False, "pc", 0) == (GAME, CALLS, 0)


def test_with_noise_cancelling_on_only_the_pc_misses_nothing():
    whole = {(p, t) for p in ("table", "headset", "pc") for t in range(CALLS + 1) if evening(True, p, t)[2] == 0}
    assert whole == {("pc", 0)}


def test_every_turn_of_the_door_costs_more_than_it_wins():
    missed = [evening(True, "headset", t)[2] for t in range(CALLS + 1)]
    assert missed == sorted(missed) and missed[1] - missed[0] == LOST_A_TURN - 1


def test_the_headset_is_drawn_between_the_two():
    x = {r.id: r.x for r in ANATOMY.regions}
    assert x["source"] < x["headset"] < x["phone"]
