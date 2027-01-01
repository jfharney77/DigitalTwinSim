"""The one idea: in a rack with ordinary power, the power ends before the height does."""

from app.engine import ACT_PHASE, WHAT_IF, fits, servers_in, simulate
from app.facts import KG, LATER_W, PSU_W, PSUS_NEEDED, RACK_UNITS, REST_W, ROOM_W, SERVER_W


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_rack_is_42_units_on_every_step():
    assert all(s.ledger.total == RACK_UNITS == 42 for s in _act().values())


def test_the_estimate_is_built_from_dells_older_server():
    assert REST_W == 5200 and SERVER_W == 11_200 + 1_000 + 5_200 == 17_400
    assert SERVER_W <= PSUS_NEEDED * PSU_W == 19_200


def test_the_count_is_the_smaller_of_height_and_power():
    assert fits(ROOM_W) == (4, 2) and servers_in(ROOM_W) == 2
    assert fits(LATER_W) == (4, 5) and servers_in(LATER_W) == 4
    # The spec's lower estimate gives the same two answers.
    assert servers_in(ROOM_W, draw_w=15_000) == 2 and servers_in(LATER_W, draw_w=15_000) == 4


def test_the_third_server_changes_nothing_in_the_rack():
    assert _rows("Room for a third, and no power for it") == _rows("The second server") == [20, 2, 20]
    assert 3 * SERVER_W > ROOM_W


def test_lower_servers_stop_at_two_as_well():
    assert servers_in(ROOM_W, units=5) == servers_in(ROOM_W, units=3) == 2
    assert _rows("Low servers would get no further") == [6, 2, 34]


def test_with_more_power_the_height_ends_it():
    assert _rows("More power, and now the height costs") == [40, 2, 0]
    assert LATER_W - 4 * SERVER_W > SERVER_W
    assert round(4 * KG, 1) == 689.2


def test_the_panel_names_the_limit():
    said = {c.key: c.headline for c in WHAT_IF.cells}
    assert said["2-2-1"].startswith("The power ends it at 2") and said["6-2-1"].startswith("The height ends it at 4")
