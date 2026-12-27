"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XPS 14's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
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


def test_the_signature_step_is_the_streaming_step():
    """Narration and trace make the same claim at the same moment."""
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "A film streamed over Wi-Fi"
    assert state.basis == "dell-claim" and state.claim_hours == 18
    for text in ("3.89 W", "2.69 W"):
        assert text in STEPS[SIGNATURE_STEP_ID].script
        assert text in state.description
    assert layer_map(ANATOMY)["soc"] == STEPS[SIGNATURE_STEP_ID].layer_reveal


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
    assert body["batteryWh"] == 70 and body["config"] == "ds14260-355-lcd-150"
    assert client.get("/api/day?config=nope").status_code == 404
    assert client.get("/api/claims").json()["claims"][0]["claimWatts"] * 24 == 70
