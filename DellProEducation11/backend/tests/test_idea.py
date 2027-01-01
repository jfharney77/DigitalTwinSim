"""The school laptop's one idea: the keyboard comes out with no more screws than it takes to open the case."""

from app.engine import ACT_PHASE, ROUTES, screws, simulate
from app.facts import ALL_SCREWS, SCREWS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_screws_are_dells_list_and_none_is_ever_lost():
    #: Dell's lines: cover 9, battery 4 + 1, audio board 2, speakers 2, touchpad 6 + 1, board 5, Wi-Fi bracket 1, display cable 1, Type-C 2, plate 2, camera 1, hinges 3 + 3.
    assert ALL_SCREWS == 9 + 4 + 1 + 2 + 2 + 6 + 1 + 5 + 1 + 1 + 2 + 2 + 1 + 3 + 3 == 43
    assert all(s.ledger.total == 43 for s in _act().values())


def test_lifting_the_keyboard_out_turns_no_further_screw():
    assert _rows("The bottom cover comes off") == _rows("The keyboard lifts out through the top") == [9, 0, 34]


def test_the_main_board_takes_23_and_leaves_ten_loose():
    assert _rows("Another laptop, and its battery") == [13, 1, 29]
    assert _rows("The main board is at the other end") == [13, 10, 20]


def test_the_battery_comes_out_before_the_main_board():
    route = ROUTES["board"]
    assert route.index("base-cover") < route.index("battery") < route.index("board")


def test_a_captive_screw_never_leaves_its_hole():
    assert SCREWS["base-cover"] == (9, 9)
    for route in ROUTES.values():
        assert screws(route)[1] == sum(SCREWS[p][0] - SCREWS[p][1] for p in route)
    tray = next(k for k in _act()["The bottom cover comes off"].looks if k.region_id == "tray")
    assert not tray.cells


def test_the_use_case_figures():
    assert 30 * sum(screws(ROUTES["keyboard"])[:2]) == 270 and [30 * n for n in (23, 10)] == [690, 300]
