"""Virtual media's one idea: the disc is wherever the file is, and it goes when that place goes."""

from itertools import product

import pytest

from app.engine import ACT_PHASE, WHAT_IF, by_laptop, minutes, read_by, simulate
from app.facts import DISC_GB, HALL_MBPS, HOME_MBPS, LID_SHUT_AT, ROW


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(label, region):
    return next(k for k in _act()[label].looks if k.region_id == region)


def test_the_disc_has_six_gigabytes_on_every_step():
    assert all(s.ledger.total == DISC_GB == 6 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert [_rows(k) for k in _act()] == [[0, 0, 6], [3, 0, 3], [0, 0, 6], [0, 0, 6], [0, 6, 0], [0, 6, 0]]
    assert [_look(k, "clock").text for k in _act()] == ["0", "20", "20", "60", "61", "next day"]


def test_the_times_come_from_the_lines():
    assert minutes(DISC_GB, HOME_MBPS) == 40 and minutes(DISC_GB, HALL_MBPS) == pytest.approx(1)
    assert ROW * minutes(DISC_GB, HOME_MBPS) == 6 * 60 + 40
    assert minutes(DISC_GB, HOME_MBPS) + ROW * minutes(DISC_GB, HALL_MBPS) == pytest.approx(50)
    assert minutes(DISC_GB, 100) == 8


def test_shutting_the_lid_takes_everything_that_came_from_the_laptop():
    for mbps, shut in product((5, 20, 50), (1, 5, 15)):
        assert by_laptop(mbps, 60, shut) == 0 < by_laptop(mbps, shut, None)
    assert by_laptop(HOME_MBPS, 60, 45) == DISC_GB, "a lid that is shut after the end does no harm"
    assert read_by(LID_SHUT_AT, HOME_MBPS) == DISC_GB / 2


def test_the_lid_and_the_home_line_never_touch_a_disc_that_is_on_the_share():
    ready = {c.headline for c in WHAT_IF.cells if c.key.startswith("2-")}
    assert len(ready) == 1 and all(c.ledger.rows[1].value == DISC_GB for c in WHAT_IF.cells if c.key.startswith("2-"))


def test_the_window_is_closed_whenever_the_laptop_has_no_part_in_it():
    for label, s in _act().items():
        if s.ledger.rows[0].value > 0:
            assert _look(label, "window").text == "open"
        if s.ledger.rows[1].value > 0:
            assert _look(label, "window").text == "closed"


def test_a_disc_from_the_share_is_still_there_at_the_end():
    last = simulate()[-1]
    assert last.ledger.rows[1].value == DISC_GB and _look(last.label, "drive").text == "still in"
