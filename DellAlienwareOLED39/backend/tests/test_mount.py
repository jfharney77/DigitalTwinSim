"""The twin's mount record names the monitor the twin models (DCI-405)."""

from app.anatomy import ANATOMY
from app.mount import MOUNTS, PROFILE_IDS
from twinkit.mount import problems


def test_one_record_for_the_monitor_the_twin_models():
    assert set(MOUNTS) == set(PROFILE_IDS) == {"aw3926qw"}
    record = MOUNTS["aw3926qw"]
    assert record.model == "AW3926QW" and record.model in ANATOMY.name
    assert problems(record) == []
    assert (record.panel_kg, record.with_stand_kg, record.vesa_mm) == (7.76, 11.22, ((100, 100),))
