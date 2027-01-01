"""The T4's one idea: the second card is worth 2.8 times because the model fits only then."""

from app.engine import ACT_PHASE, CARD_MS, MEMORY_MS, place, simulate, speed, token_ms
from app.facts import CARD_GB, MODEL_GB, ONE_CARD_TPS, SECOND_CARD_USD, SMALL_GB, SMALL_ONE_TPS, SMALL_TWO_TPS, TWO_CARD_TPS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_model_is_all_there_on_every_step():
    act = list(_act().values())
    assert all(abs(s.ledger.total - MODEL_GB) < 1e-6 for s in act[:-1])
    assert _rows("When the second card does very little") == [SMALL_GB, 0, 0]
    assert _rows("Read from the drive into memory") == [0, 0, 129.3]
    assert _rows("One card takes what it can hold") == _rows("The second card is lent to a colleague") == [96, 0, 33.3]
    assert _rows("The second card takes the rest") == [96, 33.3, 0]


def test_no_card_holds_more_than_96():
    for gb in range(1, 400):
        for cards in (0, 1, 2):
            a, b, c = place(gb, cards)
            assert max(a, b) <= CARD_GB and min(a, b, c) >= 0 and abs(a + b + c - gb) < 1e-6


def test_the_rule_gives_back_both_published_speeds():
    assert abs(speed(MODEL_GB, 1) - ONE_CARD_TPS) < 0.05 and abs(speed(MODEL_GB, 2) - TWO_CARD_TPS) < 0.05
    assert 2.7 < TWO_CARD_TPS / ONE_CARD_TPS < 2.8


def test_most_of_a_token_went_on_the_quarter_that_waited():
    on, waiting = token_ms(MODEL_GB, 1)
    assert round(on, 1) == 8.9 and round(waiting, 1) == 24.1 and 7 < MEMORY_MS / CARD_MS < 9


def test_a_model_that_fits_gains_nothing_and_the_test_agrees():
    assert all(speed(gb, 1) == speed(gb, 2) for gb in (10, 30, SMALL_GB, 96))
    assert SMALL_TWO_TPS / SMALL_ONE_TPS < 1.03
    assert abs(speed(SMALL_GB, 1) / SMALL_ONE_TPS - 1) < 0.1


def test_the_figures_in_the_use_cases():
    assert SECOND_CARD_USD == 15550
    assert round(16.2 + 600 / ONE_CARD_TPS) == 36 and round(3.1 + 600 / TWO_CARD_TPS) == 10
