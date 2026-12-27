"""The narrated tour against this twin's map and trace."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour, public_dir=PUBLIC
    )
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_pins_the_trace_step_that_makes_the_same_claim():
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert SIGNATURE_STEP_ID == "one-cable-forty-gigabits"
    assert state.label == "One cable, 40 Gb/s: the pictures keep 34.56 and the USB copy slows to 2.94"
    assert state.cables_to_laptop == 1 and state.link_gbps == 40
    assert (state.reserved_gbps, state.usb_copy_gbps) == (34.56, 2.94)
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "34.56" in script and "2.94" in script and "5.44" in script


def test_the_question_sits_before_the_signature_step_and_matches_it():
    ids = [s.id for s in TOUR.steps]
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    q = asking[0].question
    assert sum(c.correct for c in q.choices) == 1 and "2.94" in q.explanation
    assert "USB copy" in next(c.text for c in q.choices if c.correct)


def test_the_beats_quote_the_trace():
    trace = simulate()
    one = trace[STEPS["one-picture"].trace_cursor]
    assert str(one.panel_a_gbps) in STEPS["one-picture"].script and str(one.reserved_gbps) in STEPS["one-picture"].script
    hub = trace[STEPS["the-hub-shares"].trace_cursor]
    assert str(hub.hub_asked_gbps) in STEPS["the-hub-shares"].script
    second = trace[STEPS["the-second-monitor"].trace_cursor]
    assert second.phase == "chain" and str(second.reserved_gbps) in STEPS["the-second-monitor"].script
    assert trace[STEPS["three-displays-ninety-watts"].trace_cursor].phase == "charge"
    assert "121.5" in STEPS["three-displays-ninety-watts"].script
    assert trace[STEPS["not-from-usb-c"].trace_cursor].phase == "usbc_host"


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants and {1, 3, 5} <= set(variants), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
