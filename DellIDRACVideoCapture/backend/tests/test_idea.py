"""The iDRAC's one idea: the films are there in the morning, if nobody restarts the chip first."""

from app.engine import ACT_PHASE, WHAT_IF, films, pictures, playing_seconds, simulate
from app.facts import KEPT, START_MINUTES, STARTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _reads(label, region):
    return next(k.text for k in _act()[label].looks if k.region_id == region)


def test_every_start_is_counted_once_on_every_step():
    assert all(s.ledger.total == STARTS == 8 for s in _act().values())


def test_there_are_never_more_than_three_starts_on_film():
    for done in range(STARTS + 1):
        on_film, gone, coming = films(done)
        assert on_film == min(done, KEPT) <= 3 and gone == max(0, done - 3) and on_film + gone + coming == STARTS


def test_a_new_start_never_touches_the_film_of_the_crash():
    for label in ("The crash, and a first try", "Two more tries", "Five more, and five are taped over", "Somebody reads the line"):
        assert _reads(label, "crash-film") == "is there"


def test_after_a_restart_of_the_chip_no_film_of_a_start_is_left():
    assert all(films(done, chip_restarted=True)[0] == 0 for done in range(STARTS + 1))
    assert _rows("Or the chip is restarted first") == [0, 8, 0]
    assert _reads("Or the chip is restarted first", "crash-film") == "not known"


def test_the_first_film_is_lost_with_the_fourth_start():
    clean = [i for i in range(STARTS) if next(c for c in WHAT_IF.cells if c.key == f"{i}-0-0").tone == "good"]
    assert clean == [0, 1, 2]


def test_four_minutes_are_200_pictures_and_200_seconds():
    assert pictures(START_MINUTES) == 200 and playing_seconds(START_MINUTES) == 200
