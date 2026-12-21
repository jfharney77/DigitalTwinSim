"""Every monitor in ``monitors.MONITORS`` has its mount record (DCI-405)."""

from app.monitors import MONITORS
from app.mount import MOUNTS, PROFILE_IDS
from twinkit.mount import problems


def test_a_record_for_every_monitor_and_no_other():
    assert set(PROFILE_IDS) == set(MOUNTS) == set(MONITORS)
    for mid, monitor in MONITORS.items():
        record = MOUNTS[mid]
        assert record.model.lower() == mid and record.model in monitor.name
        assert record.diagonal_in == monitor.diagonal_inches
        assert problems(record) == []


def test_the_52_lists_three_patterns_and_weighs_more_than_most_arms_hold():
    u52 = MOUNTS["u5226kw"]
    assert u52.vesa_mm == ((100, 100), (200, 100), (200, 200))
    assert (u52.panel_kg, u52.with_stand_kg) == (12.95, 18.23)
    assert MOUNTS["u3225qe"].panel_kg == 6.52
