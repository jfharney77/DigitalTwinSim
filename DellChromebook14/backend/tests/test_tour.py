"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Chromebook 14's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate, summary
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
        module=app.tour, public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_first_step_in_the_cart():
    """Narration and trace make the same claim at the same moment."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "The cart charges all 30 on ExpressCharge"
    assert state.phase == "charge" and trace[state.step - 1].phase == "sleep"
    assert state.units_charging == 30 and not state.over_limit
    assert round(state.cart_wall_w) == 1263 and state.cart_limit_w == 1440
    for text in ("1,263 W", "1,440 W", "42.1 W"):
        assert text in STEPS[SIGNATURE_STEP_ID].script
        assert text in state.description
    lit = set(STEPS[SIGNATURE_STEP_ID].region_ids)
    assert {"outlet", "cart-strip", "bank-a", "bank-b"} <= lit <= set(state.active_regions)


def test_the_other_beats_stand_on_the_steps_they_describe():
    trace = simulate()
    end = trace[STEPS["the-day-in-watt-hours"].trace_cursor]
    assert end.phase == "sleep" and trace[end.step + 1].phase == "charge"
    assert (end.drawn_wh, end.pack_wh, end.pack_pct) == (27.9, 17.1, 38.0)
    for text in ("27.9", "17.1", "38 percent", "22.5"):
        assert text in STEPS["the-day-in-watt-hours"].script
    assert trace[STEPS["six-watts-and-a-panel"].trace_cursor].phase == "call"
    last = trace[STEPS["full-again"].trace_cursor]
    assert last.phase == "full" and last.step == len(trace) - 1
    s = summary()
    assert (round(s.wall_wh), round(s.stored_wh), s.minutes_to_full) == (979, 837, 90)
    for text in ("979 Wh", "837 Wh", "Ninety minutes"):
        assert text in STEPS["full-again"].script
    for text in ("1,658 W", "13.8 A", "55.3 W", "38 percent"):
        assert text in STEPS["boost-is-a-twenty-minute-problem"].script


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def test_the_question_sits_before_the_signature_step():
    ids = [s.id for s in TOUR.steps]
    asking = [s for s in TOUR.steps if s.question is not None]
    assert [ids.index(s.id) for s in asking] == [ids.index(SIGNATURE_STEP_ID) - 1]


def test_day_endpoint():
    client = TestClient(api)
    body = client.get("/api/day").json()
    assert body["batteryWh"] == 45 and body["scenario"] == "school-day"
    assert body == client.get("/api/day?scenario=school-day").json()
    assert client.get("/api/day?scenario=nope").status_code == 404
    listed = [s["id"] for s in client.get("/api/scenarios").json()]
    assert listed == ["school-day", "year-three", "boost-whole-cart", "boost-in-banks"]
    for sid in listed:
        assert client.get(f"/api/day?scenario={sid}").json()["scenario"] == sid
