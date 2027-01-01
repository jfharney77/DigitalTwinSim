"""The smart dock's one idea: it is updated with nobody there, once it has been introduced."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, hours_by_hand, night, simulate
from app.facts import DOCK_S, DOCKS, FIRMWARE_S


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_step_accounts_for_all_the_docks():
    assert all(s.ledger.total == DOCKS == 1000 for s in _act().values())


def test_no_smart_dock_is_done_without_having_been_reachable():
    ready = _rows("Each one is introduced once")
    done = _rows("Two in the morning, nobody in")
    assert ready == [0, 900, 100] and done == [880, 20, 100]
    assert done[0] + done[1] == ready[1] and done[2] == ready[2]


def test_nobody_is_there_when_the_update_runs():
    s = _act()["Two in the morning, nobody in"]
    looks = {k.region_id: k.text for k in s.looks}
    assert looks["laptop"] == "none" and "laptop" not in {e for n in s.lines for e in (n.source, n.target)}
    assert s.ledger.rows[0].value > 0


def test_a_dock_that_was_never_enrolled_needs_a_laptop():
    assert night(0, 20) == (0, 0, DOCKS)
    assert night(0, 0, 0.5) == (500, 0, 500)


def test_one_dock_takes_the_sum_of_dells_seven_times():
    assert len(FIRMWARE_S) == 7 and DOCK_S == sum(FIRMWARE_S.values()) == 272
    assert round(hours_by_hand(DOCKS), 1) == 75.6 and round(hours_by_hand(12) * 60) == 54


def test_the_floor_plan_has_a_square_for_every_five_docks():
    cols, rows = next(r.grid for r in ANATOMY.regions if r.id == "floor")
    for s in _act().values():
        cells = next(k.cells for k in s.looks if k.region_id == "floor")
        assert sum(c.count for c in cells) == cols * rows == DOCKS // 5
