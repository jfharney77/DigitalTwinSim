"""The twin's mount record names the monitor the twin models (DCI-405)."""

from app.anatomy import ANATOMY
from app.mount import MOUNTS, PROFILE_IDS
from twinkit.mount import problems


def test_one_record_for_the_monitor_the_twin_models():
    assert set(MOUNTS) == set(PROFILE_IDS) == {"u4924dw"}
    record = MOUNTS["u4924dw"]
    assert record.model == "U4924DW" and record.model in ANATOMY.name
    assert problems(record) == []
    assert (record.panel_kg, record.with_stand_kg) == (12.15, 16.30)
    assert record.vesa_mm == ((100, 100), (200, 100))
    assert record.read_on.isoformat() == "2026-12-18"
