"""The R750's one idea: a boot drive is replaced and the host never goes down."""

from app.engine import ACT_PHASE, RUNNING_W, simulate


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_host_is_never_off_during_the_repair():
    """Every host-off row is zero, and the power agrees: it never falls below running."""
    for s in _act():
        assert s.ledger.total == 0, s.label
        assert s.power_watts >= RUNNING_W, s.label


def test_the_repair_is_done_at_the_boot_card_and_no_part_under_the_lid_is_touched():
    for s in _act():
        assert "boss" in s.active_regions
        assert not {"riser1", "riser2", "riser3", "riser4", "board"} & set(s.active_regions)


def test_the_boot_bay_reaches_the_rear_wall_in_dells_picture():
    """The claim is about where the card is, so check the outline: in Dell's figure the
    rear is at the top, and the boss bay starts above every power supply."""
    from app.anatomy import LIVE_PICTURES

    top = {s.region_id: min(y for _, y in s.points) for s in LIVE_PICTURES[0].hotspots}
    assert top["boss"] < 0.06 and top["boss"] < top["psu1"]
