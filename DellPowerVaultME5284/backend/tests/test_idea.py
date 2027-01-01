"""The ME5284's one idea: 42 disks move, none of them stops, and a clock runs."""

from app.engine import ACT_PHASE, WHAT_IF, count, open_seconds, simulate
from app.facts import DISKS, FORGOTTEN_S, LIMIT_S, PER_DRAWER, STOP_S

FAILS, OUT, SWAP = "One disk fails", "The drawer comes out, and nothing stops", "Wait half a minute, then swap"
SHUT, LEFT = "Shut again, with time to spare", "Another day the drawer stays open"


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _reading(label, region):
    return next(k.text for k in _act()[label].looks if k.region_id == region)


def test_the_three_rows_are_the_84_disks_on_every_step():
    assert all(s.ledger.total == DISKS == 84 for s in _act().values())


def test_opening_a_drawer_stops_no_disk():
    for bad in (0, 1, 2):
        shut, out = count(False, bad), count(True, bad)
        assert sum(shut[:2]) == sum(out[:2]) and shut[2] == out[2] == bad
    assert _rows(FAILS) == [83, 0, 1] and _rows(OUT) == [42, 41, 1]
    assert _rows(OUT)[1] + _rows(OUT)[2] == PER_DRAWER


def test_the_cells_on_the_map_are_the_rows_of_the_ledger():
    for s in _act().values():
        cells = [(c.tone, c.count) for k in s.looks for c in k.cells]
        working = sum(n for tone, n in cells if tone in ("second", "on"))
        assert working == s.ledger.rows[0].value + s.ledger.rows[1].value, s.label


def test_the_data_is_written_again_before_the_drawer_is_opened():
    assert _reading(FAILS, "data") == "being written again" and _reading(OUT, "data") == "safe again"


def test_one_disk_fits_into_two_minutes_and_a_forgotten_drawer_does_not():
    assert open_seconds() == 70 < LIMIT_S == 120 < FORGOTTEN_S
    assert _reading(SHUT, "clock") == "1:10 of 2:00" and _rows(LEFT) == [42, 42, 0]
    assert _reading(LEFT, "fans") == "too little air"


def test_waiting_together_turns_three_disks_from_too_many_into_enough():
    assert open_seconds(2) == LIMIT_S < open_seconds(3) and open_seconds(3, together=True) == 110 < LIMIT_S < open_seconds(4, together=True)
    assert open_seconds(1, together=True) == open_seconds(1) and open_seconds(2) - open_seconds(1) == STOP_S + 20


def test_a_disk_that_has_to_be_fetched_is_always_too_late():
    for c in WHAT_IF.cells:
        if c.key.split("-")[1] != "0":
            assert c.tone == "warn" and c.headline.startswith("Too long")
