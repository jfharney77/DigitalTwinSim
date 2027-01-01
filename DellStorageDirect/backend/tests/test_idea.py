"""The direct backup's one idea: volumes no longer need the server in the middle, and file shares still do."""

from app.engine import ACT_PHASE, night, simulate
from app.facts import CELL_GB, KNOWN_PERCENT, NIGHT_GB, SHARES_GB, VOLUMES_GB


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_night_is_2400_gb_on_every_step():
    assert VOLUMES_GB + SHARES_GB == NIGHT_GB == 2400
    assert all(sum(v) == NIGHT_GB for v in _rows().values())


def test_the_steps_read_as_the_spec_has_them():
    assert list(_rows().values()) == [[2400, 0, 0, 0], [0, 500, 1500, 400], [400, 500, 1500, 0], [0, 500, 1500, 400], [400, 2000, 0, 0]]


def test_a_breakdown_of_the_server_never_touches_the_volumes():
    for shares in range(0, NIGHT_GB + 1, 100):
        up, down = night(shares, KNOWN_PERCENT, True), night(shares, KNOWN_PERCENT, False)
        assert up[1:3] == down[1:3] and down[3] == shares


def test_file_shares_never_go_straight_across():
    for known in (0, 50, 75, 90):
        assert night(NIGHT_GB, known, True)[1] == 0
        assert sum(night(SHARES_GB, known, True)[1:3]) == VOLUMES_GB


def test_without_the_direct_way_a_dead_server_costs_the_whole_night():
    assert night(SHARES_GB, KNOWN_PERCENT, False, direct=False) == (0, 0, 0, NIGHT_GB)


def test_encrypted_data_is_never_in_the_store_already():
    assert _rows()["Four times the usual traffic"][2] == 0
    assert _rows()["Four times the usual traffic"][1] == 4 * _rows()["The porter is sent home"][1]


def test_the_drawing_has_a_square_for_every_25_gb():
    assert (VOLUMES_GB // CELL_GB, SHARES_GB // CELL_GB, NIGHT_GB // CELL_GB) == (80, 16, 96)
