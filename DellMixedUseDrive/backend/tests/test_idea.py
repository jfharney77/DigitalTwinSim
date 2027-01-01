"""Mixed Use's one idea: what is missing on the label comes back as years."""

import pytest

from app.engine import ACT_PHASE, SQUARE_GB, WHAT_IF, _squares, hidden, simulate, split, years
from app.facts import FLASH_GB, LABEL_GB, RATED_TB, RATED_YEARS, SERVER_YEARS, WRITES_A_DAY


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_flash_is_the_total_on_every_step():
    assert all(s.ledger.total == FLASH_GB == 4096 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[0, 3840, 256], [3000, 840, 256], [3000, 200, 896], [3200, 0, 896], [3300, 540, 256]]


def test_the_allowed_writes_are_the_makers_writes_a_day_for_five_years():
    for kind in LABEL_GB:
        assert RATED_TB[kind] == pytest.approx(LABEL_GB[kind] / 1000 * WRITES_A_DAY[kind] * 365 * RATED_YEARS)
    assert RATED_TB["mixed"] / RATED_TB["read"] == 2.5 and hidden("mixed") / hidden("read") == 3.5


def test_the_years_at_eight_terabytes_a_day():
    assert years("read", 8) == pytest.approx(2.4) and years("mixed", 8) == pytest.approx(6)


def test_where_the_choice_turns():
    assert years("read", 3.84) == pytest.approx(SERVER_YEARS) and years("mixed", 9.6) == pytest.approx(SERVER_YEARS)


def test_the_hidden_part_never_depends_on_what_is_stored():
    for kind in LABEL_GB:
        assert {split(kind, n)[2] for n in range(0, 5000, 100)} == {hidden(kind)}


def test_data_past_the_label_is_refused_whatever_is_hidden():
    assert split("mixed", 3300) == (3200, 0, 896)
    for c in WHAT_IF.cells:
        kind, data = c.key.split("-")[:2]
        if kind == "1" and int(data) >= 3:
            assert "don't fit" in c.headline and c.tone == "warn"


def test_the_drawn_squares_are_the_flash():
    for kind in LABEL_GB:
        for n in (0, 500, 3000, 3300, 3800):
            assert sum(k for _, k in _squares(kind, n)) * SQUARE_GB == FLASH_GB
    assert _squares("read", 0)[2][1] == 4 and _squares("mixed", 0)[2][1] == 14
