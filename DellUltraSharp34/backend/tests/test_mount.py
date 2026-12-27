"""The twin's mount record names the monitor the twin models (DCI-405)."""

from app.anatomy import ANATOMY
from app.mount import MOUNTS, PROFILE_IDS
from twinkit.mount import problems


def test_one_record_for_the_monitor_the_twin_models():
    assert set(MOUNTS) == set(PROFILE_IDS) == {"u3425we"}
    record = MOUNTS["u3425we"]
    assert record.model == "U3425WE" and record.model in ANATOMY.name
    assert problems(record) == []
    # Dell's page prints pounds only: 17.15 lb and 23.83 lb.
    assert record.kg_converted
    assert (record.panel_kg, record.with_stand_kg, record.vesa_mm) == (7.78, 10.81, ((100, 100),))
