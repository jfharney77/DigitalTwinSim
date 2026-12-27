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
    assert SIGNATURE_STEP_ID == "four-pairs-two-ways"
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "High Resolution: all four pairs carry picture, and the hub drops to USB 2.0"
    assert state.pairs == ["dp"] * 4 and state.usb_mode == "usb2"
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "all four pairs" in script and "USB 2.0" in script and "0.3 Gb/s" in script and "estimate" in script


def test_the_question_sits_before_the_signature_step_and_matches_it():
    ids = [s.id for s in TOUR.steps]
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    q = asking[0].question
    assert sum(c.correct for c in q.choices) == 1
    assert "USB 2.0" in q.explanation and "estimate" in q.explanation


def test_the_numbers_the_tour_speaks_are_the_traces():
    trace = simulate()
    for sid, needles in {
        "two-for-picture-two-for-data": ("12.96", "11.26", "86.9%"),
        "ten-bits-need-more-than-two-lanes": ("14.07", "108.6%"),
        "the-older-laptop-must-choose": ("8.64", "30 Hz"),
    }.items():
        for n in needles:
            assert n in STEPS[sid].script, (sid, n)
    assert trace[STEPS["two-for-picture-two-for-data"].trace_cursor].dp_lane_share == 0.869
    assert trace[STEPS["ten-bits-need-more-than-two-lanes"].trace_cursor].share_needed == 1.086
    assert trace[STEPS["two-cables-nothing-traded"].trace_cursor].cable_trade_offs == 0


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
