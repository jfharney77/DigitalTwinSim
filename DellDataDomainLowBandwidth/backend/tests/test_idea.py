"""Low-bandwidth optimization's one idea: send the difference on a thin line, and the whole page on a fast one."""

from app.engine import ACT_PHASE, SQUARE, WHAT_IF, advice, hours, pile, simulate, split, used
from app.facts import FAST, MACHINES, SAME, THIN


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_backup_is_the_total_on_every_step():
    assert all(s.ledger.total == 1000 for s in _act())
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 0, 1000], [950, 0, 50], [950, 25, 25], [950, 25, 25], [950, 0, 50]]


def test_the_hours_of_the_story():
    assert [next(r.value for r in s.readouts if r.label == "time for the copy") for s in _act()] == ["444.4 hours", "22.2 hours", "11.1 hours", "5.6 hours", "1.1 hours"]


def test_comparing_never_sends_more():
    for same in (0, 0.5, 0.9, 0.99):
        for ratio in (1.0, 1.3, 2.0, 4.0):
            assert split(same, True, ratio)[2] <= split(same, False)[2]


def test_the_time_is_the_longer_of_two():
    for mbps in (2, 5, 10, 20, 100, 1000):
        line_alone, machines_alone = hours(25, mbps, False), hours(25, MACHINES, False)
        assert hours(25, mbps, True) == max(line_alone, machines_alone)


def test_it_helps_on_the_thin_line_and_hurts_on_the_fast_one():
    saved, whole = split(SAME, True)[2], split(SAME, False)[2]
    assert hours(saved, THIN, True) < hours(whole, THIN, False) and hours(saved, FAST, True) > hours(whole, FAST, False)
    assert used(THIN, True) == 1 and used(FAST, True) == 0.1


def test_below_two_the_advice_is_always_to_turn_it_off():
    assert not any(advice(m, 1.99) for m in (1, 2, 5, 100)) and advice(5, 2.0) and not advice(6, 3.0)
    for cell in WHAT_IF.cells:
        if cell.key.endswith("-0"):
            assert "turn it off" in cell.headline


def test_the_pile_is_drawn_to_scale():
    for same, comparing in ((0, False), (SAME, False), (SAME, True)):
        parts = split(same, comparing)
        assert sum(n for _, n in pile(*parts)) == 400 and [n * SQUARE for _, n in pile(*parts)] == [parts[2], parts[1], parts[0]]
