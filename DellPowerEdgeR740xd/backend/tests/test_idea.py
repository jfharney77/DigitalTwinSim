"""The R740xd's one idea: a drive's price depends on where it sits."""

from app.engine import ACT_PHASE, FAN, IDLE_W, simulate
from app.machine import DRIVE_W, FRONT_BAYS, MID_BAYS, REAR_BAYS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_ledger_counts_every_bay_once():
    assert _act()["Every bay at work"].ledger.total == FRONT_BAYS + MID_BAYS + REAR_BAYS == 18


def test_every_drive_adds_the_same_watts_wherever_it_sits():
    a = _act()
    for label in ("Twelve at the front", "Four over the processors", "Two at the back"):
        assert a[label].power_watts == IDLE_W + DRIVE_W * a[label].ledger.total


def test_the_middle_four_raise_the_fans_most_as_the_tour_says():
    front, mid, rear = FAN["front"] - FAN["none"], FAN["mid"] - FAN["front"], FAN["rear"] - FAN["mid"]
    assert mid > 2 * front > 0
    assert mid > front > rear > 0
    assert MID_BAYS * DRIVE_W * 3 == FRONT_BAYS * DRIVE_W      # "a third of the watts"


def test_the_tray_hides_the_processors_in_dells_picture():
    from app.anatomy import LIVE_PICTURES

    seen = {s.region_id for s in LIVE_PICTURES[0].hotspots}
    assert "mid-tray" in seen and not {"cpu1", "cpu2"} & seen
