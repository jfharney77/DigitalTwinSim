"""Controlled Turbo's one idea: the load changes and the clock doesn't, for six steps of speed."""

from app.engine import ACT_PHASE, answer_us, answers, clock, minutes, simulate, split
from app.facts import ALL_CORES, BASE, CORES, MOST_BINS, TOP


def _rows():
    return [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]


def test_forty_steps_on_every_step():
    assert all(sum(r) == TOP == 40 for r in _rows())


def test_the_numbers_of_the_story():
    assert _rows() == [[34, 6, 0], [34, 0, 6], [34, 0, 6], [33, 0, 7], [26, 0, 14], [34, 0, 6]]


def test_held_the_clock_is_the_same_for_any_number_of_busy_cores():
    for bins in range(MOST_BINS + 1):
        assert {clock(n, controlled=True, bins=bins) for n in range(1, CORES + 1)} == {ALL_CORES - bins}
        assert split(controlled=True, bins=bins)[1] == 0


def test_free_it_falls_from_the_top_to_the_all_core_speed():
    speeds = [clock(n) for n in range(1, CORES + 1)]
    assert speeds == sorted(speeds, reverse=True) and speeds[0] == TOP and speeds[-1] == ALL_CORES


def test_with_turbo_off_the_setting_changes_nothing():
    assert split(turbo=False) == split(turbo=False, controlled=True, bins=3) == (BASE, 0, 14)


def test_the_best_answers_go_and_so_do_the_late_ones():
    free, held = answers(), answers(controlled=True)
    assert len(set(held)) == 1 and min(free) < held[0] < max(free)
    assert round(held[0], 1) == 4.0 and round(min(free), 1) == 3.4 and round(max(free), 1) == 4.8


def test_turbo_off_is_even_and_slower_than_holding():
    assert round(answer_us(BASE), 1) == 5.2 > round(answer_us(ALL_CORES - MOST_BINS), 1)


def test_what_a_lone_calculation_pays():
    assert minutes(ALL_CORES) == 71 and round(100 * (TOP / ALL_CORES - 1)) == 18
