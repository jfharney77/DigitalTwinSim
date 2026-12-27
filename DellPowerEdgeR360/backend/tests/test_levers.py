"""TI-096: what buys the closet time. Each lever alone, the conductance that
never crosses, and the untouched trace."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app
from app.room import (
    CANNOT_HOLD,
    MIN_IT_WATTS,
    ROOM,
    Room,
    airflow_l_per_s,
    crossing_s,
    levers,
    ua_to_hold,
)
from app.rules import DEFAULT_BUILD, Build, ceiling_c, class_ceiling_c

client = TestClient(app)

A4 = Build("6357P", "riser", False, "none", 2, "600-platinum", 120, 0)


def test_the_default_panel_reports_dci_102s_hours_and_the_conductance():
    lv = levers()
    rows = {r.id: r for r in lv.rows}
    assert rows["as-built"].hours == 1.83 and rows["swap"].hours == 4.55
    assert rows["swap"].class_id == "A4"
    at35, at45 = lv.holds
    assert at35.ua_w_per_k == pytest.approx(45.5, abs=0.05)
    assert at35.airflow_l_per_s == pytest.approx(25, abs=0.5)
    assert at35.airflow_cfm == pytest.approx(53.5, abs=0.5)
    assert at45.ua_w_per_k == pytest.approx(23.8, abs=0.05)
    assert lv.best_ids == ["swap"]  # sliders at their defaults change nothing


@pytest.mark.parametrize("limit", [27.8, 32.6, 35.0, 36.2, 40.0, 45.0])
@pytest.mark.parametrize("watts", [100.0, 137.0, 500.0])
def test_the_returned_conductance_never_crosses_and_one_percent_less_does(limit, watts):
    room = ROOM._replace(it_watts=watts)
    ua = ua_to_hold(limit, room)
    assert crossing_s(limit, room._replace(ua_w_per_k=ua)) is None
    assert crossing_s(limit, room._replace(ua_w_per_k=ua * 0.99)) is not None


def test_ventilation_cannot_hold_a_ceiling_the_building_has_passed():
    assert ua_to_hold(24.0) is None and ua_to_hold(20.0) is None
    hot = levers(room=Room(building_c=36.0, start_c=36.0))
    assert hot.holds[0].message == CANNOT_HOLD and hot.holds[0].ua_w_per_k is None
    assert hot.match_ua_w_per_k is None


@pytest.mark.parametrize("build", [DEFAULT_BUILD, A4, DEFAULT_BUILD._replace(altitude_m=3048, slopes="guide")])
def test_shedding_load_never_shortens_any_time(build):
    last: dict[str, float] = {}
    for watts in (500.0, 400.0, 300.0, 200.0, 166.0, 150.0, MIN_IT_WATTS):
        for row in levers(build, it_watts=watts, ua=25.0).rows:
            hours = math.inf if row.hours is None else row.hours
            assert hours >= last.get(row.id, 0.0), (row.id, watts)
            last[row.id] = hours


def test_modest_ventilation_buys_less_than_the_swap_and_the_break_even_says_where():
    """The spec's title holds only above this conductance."""
    lv = levers()
    swap_hours = 4.55
    t = ceiling_c(DEFAULT_BUILD)
    at_match = crossing_s(t, ROOM._replace(ua_w_per_k=lv.match_ua_w_per_k))
    assert at_match / 3600 == pytest.approx(swap_hours, abs=0.02)
    below = {r.id: r for r in levers(ua=lv.match_ua_w_per_k - 2).rows}
    above = levers(ua=lv.match_ua_w_per_k + 2)
    assert below["ventilate"].hours < swap_hours
    assert above.best_ids == ["ventilate"]


def test_a_build_with_nothing_to_swap_has_no_swap_row():
    lv = levers(A4)
    assert [r.id for r in lv.rows] == ["as-built", "shed", "ventilate", "both"]
    assert lv.swaps == [] and len(lv.holds) == 1 and lv.best_ids == []
    assert lv.match_ua_w_per_k is None


def test_every_refused_part_is_swapped_and_the_result_keeps_a4():
    worst = Build("E-2486", "boss", True, "over25", 1, "600-platinum", 120, 0)
    lv = levers(worst)
    assert len(lv.swaps) == 5
    assert lv.rows[1].class_id == "A4"


def test_thinner_air_needs_more_of_it():
    assert airflow_l_per_s(45.0, 1609) > airflow_l_per_s(45.0, 0)
    assert airflow_l_per_s(10.0) == 0
    assert levers(A4._replace(altitude_m=1609)).holds[0].limit_c == round(class_ceiling_c("A4", 1609), 2)


def test_the_curve_is_the_closed_form_and_the_sliders_only_move_yours():
    a, b = levers().curve, levers(it_watts=300, ua=40).curve
    assert a.as_built_c == b.as_built_c == a.yours_c
    assert b.yours_c[-1] < b.as_built_c[-1] and len(a.hours) == len(a.as_built_c) == 97


def test_get_and_post_agree_and_the_bounds_hold():
    got = client.get("/api/levers?itWatts=300&ua=40&level=1")
    posted = client.post("/api/levers?level=1", json={"itWatts": 300, "ua": 40})
    assert got.status_code == posted.status_code == 200
    assert got.json() == posted.json()
    for bad in ("itWatts=501", "itWatts=99", "ua=14", "ua=121", "ua=nan"):
        assert client.get(f"/api/levers?{bad}").status_code == 422, bad
    assert client.get("/api/levers?cpu=6999P").status_code == 404
    assert client.get("/api/levers?psuType=700-titanium").json()["refused"] is True
    assert client.get("/api/levers?gpu=yes&slot=none").json()["refused"] is True


def test_the_notes_read_differently_by_level():
    low, high = (client.get(f"/api/levers?level={n}").json() for n in (1, 5))
    for key in ("lead", "buildingNote", "securityNote", "nodeNote", "estimateNote"):
        assert low[key] != high[key], key


def test_asking_for_levers_does_not_move_the_trace():
    before = [s.model_dump() for s in simulate()]
    levers(it_watts=100, ua=120)
    assert [s.model_dump() for s in simulate()] == before
