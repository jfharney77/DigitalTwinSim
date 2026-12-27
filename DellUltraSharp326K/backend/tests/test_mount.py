"""The twin's mount record names the monitor the twin models (DCI-405)."""

from app.anatomy import ANATOMY
from app.mount import MOUNTS, PROFILE_IDS
from twinkit.mount import problems


def test_one_record_for_the_monitor_the_twin_models():
    assert set(MOUNTS) == set(PROFILE_IDS) == {"u3224kb"}
    record = MOUNTS["u3224kb"]
    assert record.model == "U3224KB" and record.model in ANATOMY.name
    assert problems(record) == []
    # Dell's page prints pounds only: 19 lb and 29.3 lb.
    assert record.kg_converted
    assert (record.panel_kg, record.with_stand_kg, record.vesa_mm) == (8.62, 13.29, ((100, 100),))
