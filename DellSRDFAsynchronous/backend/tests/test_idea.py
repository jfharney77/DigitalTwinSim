"""SRDF/A's one idea: the far copy moves by whole sets, so it is a little old and never torn."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, arrivals, simulate, state
from app.facts import CYCLE_S, FIRE_AT_S, MINUTE_S, PER_SECOND, ROUND_TRIP_MS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_minute_adds_up_on_every_step():
    assert [_rows(k) for k in _act()] == [[0, 1500, 4500], [1500, 1500, 3000], [3000, 1500, 1500], [3000, 2000, 1000], [3000, 2000, 1000], [3000, 2000, 1000]]
    assert all(s.ledger.total == MINUTE_S * PER_SECOND for s in _act().values())


@pytest.mark.parametrize("cycle", [15, 30, 60])
@pytest.mark.parametrize("share", [1.0, 0.75, 0.5])
def test_the_far_book_only_ever_holds_whole_sets(cycle, share):
    for t in range(0, 700):
        now = state(t, cycle, cycle / share)
        assert now["safe"] % cycle == 0 and min(now.values()) >= -1e-9
        assert sum(now.values()) == pytest.approx(t)


def test_never_more_than_two_cycles_are_lost_while_the_line_keeps_up():
    for tenth in range(0, 6000):
        t = tenth / 10
        assert t - state(t)["safe"] <= 2 * CYCLE_S


def test_on_a_thin_line_the_loss_keeps_growing():
    lost = [t - state(t, 15, 30)["safe"] for t in (60, 300, 600)]
    assert lost[0] < lost[1] < lost[2] and lost[2] > 10 * CYCLE_S


def test_sets_arrive_in_order():
    ends = arrivals(15, 30, 600)
    assert ends == sorted(ends) and len(set(ends)) == len(ends)


def test_throwing_the_part_away_changes_no_number_in_the_book():
    assert _rows("The first building burns") == _rows("The part that came is thrown away")
    looks = {k.region_id: k.text for k in _act()["The part that came is thrown away"].looks}
    assert looks["bin"] == "500" and looks["book"] == "3,000" and looks["age"] == f"{FIRE_AT_S - 30} seconds"


def test_what_is_lost_is_the_bin_the_road_and_the_open_box():
    now = state(FIRE_AT_S)
    assert [now[k] * PER_SECOND for k in ("part", "road", "open")] == pytest.approx([500, 1000, 500])
    looks = {k.region_id: k.text for k in _act()["The far building opens"].looks}
    assert looks["lost"] == "2,000 bookings"


def test_light_needs_twenty_milliseconds():
    assert ROUND_TRIP_MS == 20


def test_the_panel_opens_on_the_story():
    k = WHAT_IF.cells[0]
    assert k.key == "0-0-0" and [r.value for r in k.ledger.rows] == [3000, 500, 1500]
