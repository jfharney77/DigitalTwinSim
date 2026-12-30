"""The MP-7850B's one idea: the question is answered at home, the done never is."""

from app.engine import ACT_PHASE, ARRAY, CELLS, FASTWRITE, PLAIN, is_done, one_write, simulate, writes_a_second
from app.facts import DISTANCE_KM, STORE_MS, WRITE_KB, round_trip_ms, sending_ms


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_the_same_unaided_write():
    assert all(s.ledger.total == 20.5 for s in _act().values()) and CELLS == 41


def test_the_journey_comes_from_the_distance_and_not_from_the_line_speed():
    assert round_trip_ms(DISTANCE_KM) == 10
    slow, fast = sending_ms(WRITE_KB, 10), sending_ms(WRITE_KB, 100)
    assert slow - fast < 0.01, "ten times the speed saves less than a hundredth of a millisecond"


def test_fastwrite_removes_one_journey_and_never_the_second():
    for km in (10, 100, 1000, 10000):
        ask, carry, store, rest = one_write(km, FASTWRITE)
        assert ask == 0 and carry == rest == round_trip_ms(km) and store == STORE_MS
    assert _rows("Ask, wait, send, wait") == [10, 10, 0.5, 0] and _rows("The question stays at home") == [0, 10, 0.5, 10]
    assert (writes_a_second(1000, PLAIN), writes_a_second(1000, FASTWRITE)) == (48, 95)


def test_no_write_is_done_without_the_far_array():
    assert not any(is_done(1000, h, far_up=False) for h in (PLAIN, FASTWRITE, ARRAY))
    dark = _act()["The far array goes dark"]
    assert not [n for n in dark.lines if n.tone == "good"], "nobody reports a done"
    assert {k.region_id: k.text for k in dark.looks}["answer-desk"] == "says yes"


def test_every_other_step_has_its_done_from_the_far_array():
    for label, s in _act().items():
        if label != "The far array goes dark":
            assert any(n.source == "far-array" and n.tone == "good" for n in s.lines), label


def test_a_cut_circuit_loses_no_write():
    cut = _act()["One of the two circuits is cut"]
    assert _rows("One of the two circuits is cut") == _rows("The question stays at home")
    assert any(n.source == "circuit-2" and n.target == "far-switch" for n in cut.lines)


def test_fastwrite_gives_an_array_that_helps_itself_nothing():
    assert one_write(1000, ARRAY) == one_write(1000, FASTWRITE)
