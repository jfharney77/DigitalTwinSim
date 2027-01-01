"""The R8815's one idea: what is behind one lid has to pass through one network."""

import pytest

from app.engine import ACT_PHASE, hours, lost, pace, simulate, two_homes
from app.facts import BOX_TB, DRIVE_TB, DRIVES, SMALL_BOXES, WORKDAY_H


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_data_is_4915_tb_on_every_step():
    assert all(s.ledger.total == BOX_TB == int(DRIVES * DRIVE_TB) == 4915 for s in _act().values())


def test_the_figures_of_the_story():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act().values()] == [(4915, 0), (0, 4915), (1440, 3475), (4915, 0), (4669, 246)]


def test_the_time_is_the_amount_over_the_slowest_part():
    assert pace().limit == "network" and pace().tb_an_hour == pytest.approx(180)
    assert hours(BOX_TB, pace()) == pytest.approx(27.3, abs=0.01) and hours(lost(SMALL_BOXES), pace()) == pytest.approx(1.4, abs=0.05)


def test_beyond_560_gigabits_twenty_drives_cannot_write_faster():
    assert pace(559).limit == "network" and pace(561).limit == "writing"
    assert pace(800) == pace(1600) and pace(1600, 100).tb_an_hour > pace(1600).tb_an_hour


def test_one_of_twenty_small_boxes_risks_a_twentieth():
    assert lost(SMALL_BOXES) == round(BOX_TB / SMALL_BOXES) == 246


def test_more_than_two_thirds_hang_on_one_copy_after_a_working_day():
    assert (BOX_TB - two_homes(1, WORKDAY_H, pace())) / BOX_TB > 2 / 3


def test_the_figures_of_the_two_buyers():
    assert hours(BOX_TB, pace(1900, 380)) == pytest.approx(5.75, abs=0.05) and pace(1900, 380).limit == "network"
    assert hours(4000, pace()) == pytest.approx(22.2, abs=0.05)


def test_the_catalog_times():
    assert hours(8 * DRIVE_TB, pace()) == pytest.approx(10.9, abs=0.05) and hours(20 * 61.44, pace()) == pytest.approx(6.8, abs=0.05)
