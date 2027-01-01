"""The one idea: with the arm no cable comes off for a job under the lid, and the arm is in front of jobs at the back."""

from app.engine import ACT_PHASE, cables_off, keeps_running, moves, pieces, simulate, WHAT_IF
from app.facts import ARM_DEPTH, CABLES, DEPTH_WITH_ARM, DEPTH_WITHOUT, POWER_CORDS

JOBS = ("fan-running", "fan-off", "supply", "drive")


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _text(s, region):
    return next(k.text for k in s.looks if k.region_id == region)


def test_twenty_cables_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[10, 10, 0], [10, 10, 0], [10, 0, 10], [10, 10, 0], [9, 9, 2]]
    assert all(s.ledger.total == 2 * CABLES == 20 for s in _act())


def test_a_server_in_the_aisle_has_its_cables_in_the_arm_or_off():
    for s in _act():
        a, b, _ = [r.value for r in s.ledger.rows]
        if _text(s, "aisle-b"):
            assert b == 0
        if _text(s, "aisle-a"):
            assert a == CABLES and _text(s, "running") == "2 of 2"


def test_with_fixed_rails_nothing_slides_out():
    for c in WHAT_IF.cells:
        _, rails, job = map(int, c.key.split("-"))
        assert ("lifted out" in c.headline) == (rails == 1 and job < 2)


def test_changing_a_supply_takes_off_one_cord_and_never_stops_the_server():
    assert all(cables_off(b, "supply") == 1 and keeps_running(b, "supply") for b in ("left", "right", "none", "fixed"))
    assert [pieces(b, "supply") for b in ("left", "right", "none")] == [1, 4, 0]


def test_the_arm_never_costs_a_cable():
    for job in JOBS:
        assert cables_off("left", job) == cables_off("right", job) <= cables_off("none", job) == cables_off("fixed", job)
    assert moves(cables_off("none", "fan-running")) == 20 and cables_off("left", "fan-off") == POWER_CORDS


def test_the_depth_is_the_difference_of_dells_two_figures():
    assert DEPTH_WITH_ARM - DEPTH_WITHOUT == ARM_DEPTH == 129
