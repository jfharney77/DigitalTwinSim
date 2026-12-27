"""DCI-249: the cable sets the USB-C budget."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import ADAPTER_RATING_W, _steps, simulate
from app.main import app as api
from app.tour import TOUR_RESPONSE
from app.usbc import (
    LOW_VOLTS,
    PD_VOLTS,
    board_max_w,
    cable_ohms,
    contract,
    source_power_for,
    supplies_response,
    usbc_ledger,
)

LOADS = {s["phase"]: s["loads"] for s in _steps()}


def _supply(sid: str):
    return next(s for s in supplies_response().supplies if s.id == sid)


def _rows(sid: str):
    return {r.phase: r for r in _supply(sid).steps}


def test_allowed_resistance_follows_the_rated_current():
    assert cable_ohms(5) == pytest.approx(0.15)
    assert cable_ohms(3) == pytest.approx(0.25)


def test_the_smaller_of_source_and_cable_sets_the_current():
    assert contract(100, 5).max_amps == 5
    assert contract(100, 3).max_amps == 3
    assert contract(65, 5).max_amps == 3.25
    assert contract(45, 3).max_amps == 2.25


def test_what_reaches_the_board():
    got = {
        s.id: (s.board_max_watts, s.board_max_low_watts) for s in supplies_response().supplies
    }
    assert got["barrel"] == (90, 90)
    assert got["usbc-100-5a"] == (96.25, 91.25)
    assert got["usbc-100-3a"] == (57.75, 54.75)


def test_the_right_cable_is_worth_less_than_the_ten_watts_on_the_label():
    loaded = _rows("usbc-100-5a")["loaded"]
    assert (loaded.headroom_watts, loaded.headroom_low_watts) == (11.25, 6.25)
    barrel = _rows("barrel")["loaded"].headroom_watts
    assert 0 < loaded.headroom_low_watts - barrel < loaded.headroom_watts - barrel < 10


def test_the_ordinary_cable_fits_only_the_light_steps():
    rows = _rows("usbc-100-3a")
    assert {p: r.over_watts for p, r in rows.items() if r.over_watts} == {
        "burst": 20.25, "sustained": 12.25, "loaded": 27.25,
    }
    # A bigger label does not help: the cable is the limit.
    assert _supply("monitor-90-3a").board_max_watts == _supply("usbc-100-3a").board_max_watts


def test_a_90_watt_monitor_is_not_the_90_watt_barrel():
    loaded = _rows("monitor-90-5a")["loaded"]
    assert 0 < loaded.headroom_watts < _rows("barrel")["loaded"].headroom_watts
    assert loaded.over_low_watts > 0


@pytest.mark.parametrize("volts", [PD_VOLTS, LOW_VOLTS])
@pytest.mark.parametrize("amps", [3.0, 5.0])
def test_source_power_is_the_inverse_of_board_power(volts, amps):
    r = cable_ohms(amps)
    for current in (0.1, 1.0, amps / 2, amps):
        board = volts * current - current**2 * r
        assert source_power_for(board, volts, r) == pytest.approx(volts * current)


def test_the_loaded_step_heats_the_right_cable():
    row = _rows("usbc-100-5a")["loaded"]
    assert row.source_watts == pytest.approx(87.9, abs=0.05)
    assert row.cable_loss_watts == pytest.approx(row.source_watts - 85, abs=0.01)


def test_shortfall_never_falls_as_the_cable_gets_worse():
    c = contract(100, 3)
    overs = [usbc_ledger(LOADS["loaded"], c, r / 100, PD_VOLTS)["over"] for r in range(0, 41, 5)]
    assert overs == sorted(overs) and overs[0] == 25 and overs[-1] > overs[0]


def test_a_perfect_cable_and_enough_current_give_back_the_rating():
    c = contract(100, 5)
    assert board_max_w(c, 0, PD_VOLTS) == 100
    assert source_power_for(85, PD_VOLTS, 0) == 85


def test_a_load_no_current_can_deliver_is_refused():
    with pytest.raises(ValueError):
        source_power_for(1000, PD_VOLTS, 0.15)


def test_a_short_supply_reports_only_the_shortfall():
    for s in supplies_response().supplies:
        for r in s.steps:
            flows = (r.source_watts, r.wall_watts, r.adapter_loss_watts)
            assert all((f is None) == (r.over_watts > 0) for f in flows), (s.id, r.phase)


def test_the_barrel_row_is_the_trace():
    assert _supply("barrel").source_rating_watts == ADAPTER_RATING_W
    for r, s in zip(_supply("barrel").steps, simulate(), strict=True):
        assert (r.headroom_watts, r.over_watts, r.wall_watts) == (
            s.headroom_watts, s.over_budget_watts, s.wall_watts,
        )


def test_the_endpoint_says_the_response_is_unpublished():
    body = TestClient(api).get("/api/supplies").json()
    assert "not published" in body["caveat"]
    assert [s["id"] for s in body["supplies"]][0] == "barrel"


def test_the_tour_beat_quotes_this_module():
    steps = TOUR_RESPONSE.tour.steps
    ids = [s.id for s in steps]
    at = ids.index("the-cable-is-part-of-the-brick")
    assert ids[at - 1] == "the-brick-is-the-budget"
    beat = steps[at]
    assert simulate()[beat.trace_cursor].phase == "loaded"
    short = _rows("usbc-100-3a")["loaded"].over_watts
    spare = _rows("usbc-100-5a")["loaded"].headroom_watts
    assert f"{short:.0f} W short" in beat.script
    assert f"{spare:.0f} W spare" in beat.script
