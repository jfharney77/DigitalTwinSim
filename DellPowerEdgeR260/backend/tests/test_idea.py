"""The R260's one idea: a shorter server lets the door close, and large disks pay for it."""

from app.engine import ACT_PHASE, fit_in, simulate
from app.facts import CABINET_MM, CABLE_MM, COVER_R250_MM, COVER_R260_MM, R250_MM, R250_WALL_MM, R260_CABLED_MM, R260_MM, RAIL_KIT_MM


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _said(state, label):
    return next(r.value for r in state.readouts if r.label == label)


def test_the_cabinet_is_600_mm_on_every_step():
    assert all(s.ledger.total == CABINET_MM == 600 for s in _act().values())


def test_the_rows_are_the_lengths_dell_gives():
    rows = {k: [r.value for r in s.ledger.rows] for k, s in _act().items()}
    assert rows["The older server goes in"] == [563, 37, 0]
    assert rows["The shorter one goes in"] == [461, 75, 64]
    assert rows["The build with large disks"] == rows["A large disk dies"] == [427, 75, 98]


def test_the_door_closes_exactly_when_the_cables_have_their_room():
    for depth in range(450, 800):
        for server in (R250_MM, R260_MM, R260_CABLED_MM):
            taken, given, left, out = fit_in(depth, server, CABLE_MM)
            assert taken + given + left == depth and min(taken, given, left, out) >= 0
            assert (out == 0) == (given == CABLE_MM)
    assert _said(_act()["The older server goes in"], "the door") == "does not close"
    assert _said(_act()["The shorter one goes in"], "the door") == "closes"


def test_the_cover_does_not_change_the_difference():
    assert abs((R250_MM + COVER_R250_MM) - (R260_MM + COVER_R260_MM) - (R250_MM - R260_MM)) < 1


def test_the_older_server_is_too_long_even_to_its_rear_wall():
    assert CABINET_MM - R250_WALL_MM < CABLE_MM


def test_only_a_large_disk_stops_the_server():
    for s in _act().values():
        drives = next((k.text for k in s.looks if k.region_id == "drives"), "")
        if drives == "6 small":
            assert _said(s, "the server") == "running"
        if drives == "1 dead":
            assert _said(s, "the server") == "switched off"


def test_dells_rails_do_not_fit_this_cabinet():
    assert RAIL_KIT_MM > CABINET_MM
