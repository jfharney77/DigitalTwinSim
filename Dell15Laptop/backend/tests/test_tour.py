"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Dell 15's."""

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


def test_the_signature_step_is_the_second_run_of_the_pass():
    """Narration and trace make the same claim at the same moment: the same
    pass on two channels gets exactly twice the rate."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert SIGNATURE_STEP_ID == "second-stick-is-the-graphics-card"
    assert state.label == "The same pass on two channels: 832 GFLOP/s"
    assert state.phase == "render2" and state.rendering
    first = next(s for s in trace if s.phase == "render")
    assert state.attainable_gflops == 2 * first.attainable_gflops
    assert state.graphics_brand == "Intel Iris Xe Graphics"
    script = STEPS[SIGNATURE_STEP_ID].script
    for text in ("832", "83.2", "24"):
        assert text in script and text in state.description, text
    assert "second stick is the graphics card" in script
    assert layer_map(ANATOMY)["dimm-b"] == STEPS[SIGNATURE_STEP_ID].layer_reveal
    assert {"gpu", "dimm-a", "dimm-b"} <= set(STEPS[SIGNATURE_STEP_ID].region_ids)


def test_the_tour_says_what_dell_does_not_list():
    last = TOUR.steps[-1]
    assert "no two-module DDR5 build" in last.script
    assert "estimate" in last.script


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


def test_the_tour_plays_the_default_scenario():
    client = TestClient(api)
    body = client.get("/api/channels").json()
    assert body["scenario"] == "as-sold"
    cursors = [s.trace_cursor for s in TOUR.steps]
    assert max(cursors) < len(body["trace"])
