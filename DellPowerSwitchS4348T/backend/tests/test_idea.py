"""The S4348T-ON's one idea: the cables stay in the walls, and the price is paid in watts."""

from app.engine import ACT_PHASE, GOOD, WHAT_IF, full_speed, places, simulate
from app.facts import COPPER_MAX_W, COPPER_W, EXTRA_KWH_A_YEAR, EXTRA_W, EXTRA_W_PER_PORT, FIBRE_MAX_W, FIBRE_W, PORTS, WALLS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_all_48_places():
    assert [_rows(label) for label in _act()] == [[0, 0, 48], [36, 12, 0], [18, 30, 0], [36, 6, 6], [32, 6, 10]]
    assert sum(n for _, _, n in WALLS) == PORTS == 48


def test_a_cable_carries_no_more_than_its_grade_and_length_allow():
    assert full_speed("Cat 6A", 100) and full_speed("Cat 6", 55)
    assert not full_speed("Cat 6A", 101) and not full_speed("Cat 6", 56) and not full_speed("Cat 5e", 5)
    assert GOOD == 36


def test_copper_never_takes_less_power_than_fibre():
    assert COPPER_W > FIBRE_W and COPPER_MAX_W > FIBRE_MAX_W
    assert EXTRA_W == 103 and 2 < EXTRA_W_PER_PORT < 2.2 and round(EXTRA_KWH_A_YEAR) == 902


def test_a_new_cable_is_counted_once_and_stays_new():
    new = [_rows(label)[2] for label in _act()][1:]
    assert new == sorted(new)
    for label, s in _act().items():
        used = sum(c.count for k in s.looks if k.region_id in ("cat6a", "cat6", "cat5e") for c in k.cells if c.tone != "off")
        assert used + _rows(label)[2] == PORTS


def test_the_map_shows_the_ledger():
    for label, s in _act().items():
        cells = [c for k in s.looks if k.region_id in ("cat6a", "cat6", "cat5e") for c in k.cells]
        assert [sum(c.count for c in cells if c.tone == t) for t in ("good", "second")] == _rows(label)[:2]


def test_a_computer_that_cannot_take_it_never_makes_a_place_faster():
    for good in range(PORTS + 1):
        assert places(good, with_socket=0.5)[0] <= places(good)[0] <= good


def test_with_no_good_copper_the_switch_gives_nothing_for_its_watts():
    assert next(c for c in WHAT_IF.cells if c.key == "3-0-0").ledger.rows[0].value == 0
