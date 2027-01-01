"""The program's one idea: a sign is not a certainty, so moving the line trades one mistake for the other."""

from app.engine import ACT_PHASE, BANDS, NEVER, _band, simulate, year
from app.facts import DEATHS, DYING, HEALTHY, LAPTOPS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_a_thousand_laptops_on_every_step():
    assert LAPTOPS == 1000 and DEATHS == 40
    assert all(s.ledger.total == LAPTOPS for s in _act().values())


def test_the_five_years():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act().values()] == [
        (960, 0, 40, 0), (955, 22, 18, 5), (954, 28, 12, 6), (957, 20, 20, 3), (954, 14, 26, 6)]


def test_moving_the_line_never_improves_both_mistakes():
    for covered in (100, 80, 50):
        for monthly in (False, True):
            for line_at in range(1, NEVER):
                _, _, died, wrong = year(line_at, covered, monthly)
                _, _, died_later, wrong_later = year(line_at + 1, covered, monthly)
                assert died_later >= died and wrong_later <= wrong


def test_no_line_brings_both_mistakes_to_zero():
    assert all(year(k)[2] + year(k)[3] > 0 for k in range(1, NEVER + 1)) and year(1)[2] == DYING[0]


def test_the_forty_are_always_forty():
    for line_at in range(1, NEVER + 1):
        for covered in (100, 80, 50):
            for monthly in (False, True):
                _, in_time, died, _ = year(line_at, covered, monthly)
                assert in_time + died == DEATHS


def test_a_laptop_without_the_program_is_never_exchanged():
    assert all(year(k, covered=0)[1] == year(k, covered=0)[3] == 0 for k in range(1, NEVER + 1))


def test_the_drawing_shows_the_same_laptops_as_the_ledger():
    for line_at, covered, monthly in ((NEVER, 100, False), (3, 80, False), (3, 100, False), (4, 100, False), (3, 100, True)):
        cells = [dict(_band(p, line_at, covered, monthly)) for p in range(BANDS)]
        well, in_time, died, wrong = year(line_at, covered, monthly)
        assert sum(c["good"] for c in cells) == in_time and sum(c["on"] for c in cells) == wrong and sum(c["warn"] for c in cells) == died
        assert cells[0]["second"] * 10 + sum(c["second"] for c in cells[1:]) == well
        assert all(n >= 0 for c in cells for n in c.values())
    assert HEALTHY[0] % 10 == 0
