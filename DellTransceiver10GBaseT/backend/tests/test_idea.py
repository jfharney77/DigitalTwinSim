"""The module's one idea: the socket looks the same and reaches 30 m, where a built-in one reaches 100."""

from app.engine import ACT_PHASE, WHAT_IF, _answer, simulate, speed
from app.facts import FAR, MODULE_10G_M, NEAR, PRICE, RACKS, SERVERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_server_is_counted_once_on_every_step():
    assert all(s.ledger.total == SERVERS == 24 for s in _act().values())


def test_no_server_beyond_30_metres_counts_on_full_speed_with_a_module():
    assert speed(MODULE_10G_M) == 10
    assert all(speed(m) < 10 for m in range(MODULE_10G_M + 1, 200))


def test_with_built_in_sockets_everything_within_100_metres_is_safe():
    assert all(speed(m, "socket") == 10 for m in range(1, 101)) and speed(101, "socket") == 0


def test_the_story_is_worked_out_from_the_lengths():
    assert _rows("A copper socket for the near ones") == [NEAR, 0, FAR] == [14, 0, 10]
    assert _rows("The same module for the far ones") == [sum(n for m, n in RACKS if speed(m) == 10), 10, 0]
    assert _rows("Glass for the far ones") == [24, 0, 0]


def test_moving_a_rack_changes_the_count_though_nothing_was_bought():
    before, after = _act()["Glass for the far ones"], _act()["A rack moves, and four connections get worse"]
    assert before.readouts == after.readouts and _rows(after.label) == [20, 4, 0]


def test_the_ten_far_modules_cost_what_the_page_says():
    assert (NEAR * PRICE, FAR * PRICE, SERVERS * PRICE) == (14_266, 10_190, 24_456)


def test_the_panel_can_take_the_hall_of_the_story():
    assert [r.value for r in _answer(None, "module", 0)[0].rows] == _rows("The same module for the far ones")
    assert [r.value for r in _answer(None, "module", FAR)[0].rows] == _rows("Glass for the far ones")


def test_a_server_has_the_colour_of_its_speed_and_not_of_its_cable():
    for s in _act().values():
        racks = [c for k in s.looks if k.region_id.startswith("rack-") or k.region_id == "free-place" for c in k.cells]
        assert [sum(c.count for c in racks if c.tone == t) for t in ("good", "warn", "off")] == _rows(s.label)


def test_the_panel_turns_at_30_metres():
    assert [r.value for r in _answer(30, "module", 0)[0].rows] == [24, 0, 0]
    assert [r.value for r in _answer(60, "module", 0)[0].rows] == [12, 12, 0]
    assert [r.value for r in _answer(60, "module", 12)[0].rows] == [24, 0, 0]
    assert len(WHAT_IF.cells) == 8 * 2 * 5
