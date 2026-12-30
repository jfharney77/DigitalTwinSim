"""The P8624QT's one idea: the height of the letter decides who can read, and the number of dots does not."""

from app.engine import ACT_PHASE, WHAT_IF, capital, dots, reach, seat, seats, shown, simulate
from app.facts import CAPITAL_MM, DOTS_HIGH, PAGE_H_MM, ROWS_M, SCREEN_H_MM


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_thirty_seats_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[5, 0, 25], [10, 10, 10], [20, 10, 0], [30, 0, 0], [20, 10, 0]]
    assert all(s.ledger.total == 30 for s in _act())


def test_every_seat_is_judged_from_its_own_distance():
    for times in (1, 1.7, 2.4, 5):
        letter = capital(times)
        easy, limit = reach(letter, 15), reach(letter, 10)
        for d in ROWS_M:
            assert seat(d, letter) == ("easy" if d <= easy else "effort" if d <= limit else "no")


def test_a_whole_page_has_ten_millimetre_capitals_that_carry_to_the_first_row():
    assert round(capital(1)) == 10 and dots(1) == 20
    assert round(reach(capital(1), 15), 1) == 2.3 and round(reach(capital(1), 10), 2) == 3.45 and reach(capital(1), 10) < ROWS_M[1]
    assert abs(SCREEN_H_MM / PAGE_H_MM - 3.6) < 0.02 and CAPITAL_MM == 2.8


def test_twice_the_dots_change_no_seat():
    by_key = {c.key: c for c in WHAT_IF.cells}
    for t in range(6):
        for rule in range(2):
            four, eight = by_key[f"{t}-2-{rule}"], by_key[f"{t}-3-{rule}"]
            assert four.ledger == eight.ledger and four.headline != eight.headline
    assert dots(1, 2 * DOTS_HIGH) in (40, 41)


def test_larger_letters_always_cost_some_of_the_page():
    share = [shown(t) for t in (1, 1.5, 2, 3, 4, 5)]
    assert share == sorted(share, reverse=True) and len(set(share)) == 6
    assert [round(shown(t) * 100) for t in (1, 2, 3, 5)] == [100, 50, 28, 10]


def test_the_larger_screen_is_worth_the_last_two_rows():
    assert seats(capital(5))[0] - seats(capital(5, 55))[0] == 10


def test_numbers_quoted_in_the_prose():
    assert round(9.5 * 4.36) == 41 and round(4 * 4.36) == 17 and round(9.5 * 2.91) == 28
    assert round(SCREEN_H_MM / (9.5 * 4.363 * 1.7)) == 15
    assert reach(capital(3, 55), 15) > 4 and reach(capital(2), 15) > 4
