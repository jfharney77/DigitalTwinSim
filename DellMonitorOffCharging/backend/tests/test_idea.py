"""The monitor's one idea: its button ends the picture, and the cable is another matter."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, battery_lasts, battery_left, day_wh, hours, simulate
from app.facts import LAPTOP_ASLEEP_W, LAPTOP_AWAKE_W, OFF_W, PICTURE_HOURS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _reads(label):
    return {k.region_id: k.text for k in _act()[label].looks}


def test_every_hour_of_the_day_is_counted_once():
    assert all(s.ledger.total == 24 for s in _act().values())
    assert all(sum(hours(p, stays, c)) == 24 for p in range(25) for stays in (True, False) for c in (True, False))


def test_the_days_energy():
    assert day_wh(8, False, 0, True) == pytest.approx(212.8)
    assert day_wh(8, True, 0, True) == pytest.approx(452.8)
    assert day_wh(8, True, LAPTOP_AWAKE_W, True) == pytest.approx(692.8)


def test_with_nothing_on_the_cable_the_menu_line_changes_nothing():
    cells = {c.key: c for c in WHAT_IF.cells}
    for p in range(3):
        assert cells[f"0-0-{p}"].ledger == cells[f"0-1-{p}"].ledger and cells[f"0-0-{p}"].headline == cells[f"0-1-{p}"].headline


def test_the_button_never_changes_what_the_laptop_draws_while_charging_is_on():
    s = _act()["The laptop stays on the cable, awake"]
    assert _reads(s.label)["lamp"] == "dark" and _reads(s.label)["laptop"] == f"uses {LAPTOP_AWAKE_W} W"
    assert _reads(s.label)["meter"] == f"{OFF_W + LAPTOP_AWAKE_W:g} W"


def test_without_the_cable_an_awake_laptop_is_never_fuller_in_the_morning():
    for picture in range(25):
        assert battery_left(picture, LAPTOP_AWAKE_W, False) <= 1
    assert battery_lasts(LAPTOP_AWAKE_W) == 4 and battery_left(PICTURE_HOURS, LAPTOP_AWAKE_W, False) == 0
    assert battery_left(PICTURE_HOURS, LAPTOP_ASLEEP_W, False) > 0.4


def test_for_a_laptop_that_stays_awake_neither_setting_is_good():
    cells = {c.key: c for c in WHAT_IF.cells}
    assert cells["3-0-1"].tone == cells["3-1-1"].tone == "warn"
    assert all(cells[f"{n}-{c}-1"].tone == "good" for n in (0, 1, 2) for c in (0, 1))
