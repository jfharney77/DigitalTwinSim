"""The ME5's one idea: it is quick to notice and slow to carry."""

from app.engine import ACT_PHASE, SQUARE_GB, book, carried, gb_per_hour, goes_down, hours_for, most_that_fits, simulate
from app.facts import FAST_GB, PIECE_MB, PROJECT_GB, SLOW_GB, TRIP_MB, TRIP_SECONDS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_fast_disks_are_the_total_on_every_step():
    assert all(s.ledger.total == FAST_GB == 2000 for s in _act().values())


def test_no_five_seconds_carry_more_than_80_mb():
    trip = TRIP_SECONDS / 3600
    for n in range(0, 13000, 500):
        assert (carried((n + 1) * trip) - carried(n * trip)) * 1000 <= TRIP_MB + 1e-6
    assert TRIP_MB // PIECE_MB == 20


def test_the_day_as_it_goes():
    assert _rows("Ten o'clock") == [58, 1842, 100]
    assert _rows("Five o'clock, and everyone goes home") == [461, 1439, 100]
    assert _rows("The next morning, everything is fast") == [1000, 900, 100]


def test_a_thousand_gigabytes_arrive_at_02_22():
    minutes = 9 * 60 + int(hours_for(PROJECT_GB) * 60)
    assert (minutes // 60 - 24, minutes % 60) == (2, 21) and round(hours_for(PROJECT_GB) * 60) == 1042
    assert gb_per_hour() == 57.6 and round(hours_for(800)) == 14


def test_nothing_goes_down_below_the_mark():
    assert not goes_down(0.949) and goes_down(0.95)
    assert all(book(carried(h)).rows[2].value == FAST_GB - most_that_fits(FAST_GB) for h in range(30))


def test_what_does_not_fit_never_becomes_fast():
    assert carried(10_000, project=3000) == 1900 < 3000
    assert carried(10_000, project=3000, fast=4000) == 3000


def test_the_next_project_starts_at_nothing():
    assert _rows("The Monday after, another project") == [0, 1900, 100]


def test_the_shelves_hold_what_the_story_says():
    assert FAST_GB // SQUARE_GB == 100 and SLOW_GB // SQUARE_GB == 400
