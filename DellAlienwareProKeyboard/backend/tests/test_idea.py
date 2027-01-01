"""The keyboard's one idea: nine tenths of the battery goes into light."""

import pytest

from app.engine import ACT_PHASE, lasts, light_rate, radio_rate, simulate, used
from app.facts import BLUETOOTH_HOURS, DARK_HOURS, FULL_HOURS, HALF_HOURS, WEEK_HOURS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_one_charge():
    assert all(s.ledger.total == 100 for s in _act().values())
    for level in ("off", "half", "full"):
        for hours in range(0, 1000, 7):
            for share in (0.25, 0.5, 1.0):
                parts = used(level, hours, share)
                assert min(parts) >= 0 and sum(parts) == pytest.approx(100)


def test_the_counts_of_the_act():
    assert _rows("A week with the lights on") == [5.0, 50.6, 44.4]
    assert _rows("The same week in the dark") == [5.0, 0, 95.0]
    assert _rows("In the dark, over Bluetooth") == [2.2, 0, 97.8]
    assert _rows("As bright as it goes") == [3.8, 96.2, 0]
    assert _rows("Lights only while you type") == [5.0, 25.3, 69.7]


def test_dells_run_times_come_back_out():
    assert lasts("half") == pytest.approx(HALF_HOURS) and lasts("full") == pytest.approx(FULL_HOURS)
    assert lasts("off") == pytest.approx(DARK_HOURS) and lasts("off", run=BLUETOOTH_HOURS) == pytest.approx(BLUETOOTH_HOURS)


def test_nine_tenths_go_into_light():
    share = light_rate("half") / (light_rate("half") + radio_rate())
    assert share == pytest.approx(1 - HALF_HOURS / DARK_HOURS) and round(share, 2) == 0.91
    assert round(light_rate("half") / radio_rate()) == 10


def test_the_light_never_changes_what_radio_and_keys_take():
    for hours in (10, 20, FULL_HOURS):
        assert used("off", hours)[0] == used("half", hours)[0] == used("full", hours)[0]
    assert _rows("A week with the lights on")[0] == _rows("The same week in the dark")[0] == round(100 * WEEK_HOURS / DARK_HOURS, 1)


def test_more_light_never_lasts_longer():
    assert lasts("off") > lasts("half", 0.25) > lasts("half", 0.5) > lasts("half") > lasts("full")
    assert round(lasts("half", 0.5)) == 132
