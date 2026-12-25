"""The R650's one idea: RAID that costs none of three slots."""

from app.engine import ACT_PHASE, WANTED, simulate
from app.machine import SLOTS


def _rows():
    return [(s.label, {r.label: r.value for r in s.ledger.rows}, s.ledger.total) for s in simulate() if s.phase == ACT_PHASE]


def test_there_are_always_three_slots():
    assert all(total == SLOTS == 3 for _, _, total in _rows())


def test_raid_uses_none_of_them_as_built_and_one_in_the_what_if():
    *built, (label, what_if, _) = _rows()
    assert all(rows["RAID controller"] == 0 for _, rows, _ in built)
    assert label.startswith("If ") and what_if["RAID controller"] == 1


def test_every_wanted_card_fits_as_built_and_one_does_not_otherwise():
    *built, (_, what_if, _) = _rows()
    cards = lambda rows: rows["100 GbE network cards"] + rows["Fibre Channel card"]  # noqa: E731
    assert cards(built[-1][1]) == WANTED and built[-1][1]["Free"] == 0
    assert cards(what_if) == WANTED - 1 and what_if["Free"] == 0


def test_dells_picture_shows_the_controller_in_front_of_the_backplane():
    """Front is at the bottom, so further down the picture is further forward."""
    from app.anatomy import LIVE_PICTURES

    top = {s.region_id: min(y for _, y in s.points) for s in LIVE_PICTURES[0].hotspots}
    assert top["perc"] > top["backplane"] > top["riser2"]
