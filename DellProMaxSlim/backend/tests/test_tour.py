"""The tour against this twin's map and trace; the shared rules live in
``twinkit.testing.assert_tour_invariants``."""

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
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
                           module=app.tour, public_dir=PUBLIC)


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_three_ceilings_at_the_peak():
    assert SIGNATURE_STEP_ID == "three-ceilings"
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "peak"
    assert state.label == "Peak — the rail, not the processor, sets the burst"
    assert state.cpu_binding == "rail" and state.slot_headroom_watts >= 0
    assert state.headroom_watts > 0
    for level in (1, 3, 5):
        body = TestClient(api).get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        assert f"{state.cpu_watts:g}" in script and f"{state.dc_watts:g}" in script, level


def test_the_cooler_beat_is_the_longest_stage():
    trace = simulate()
    step = STEPS["the-cooler-picks-the-hours"]
    assert trace[step.trace_cursor].phase == "sustained"
    assert trace[step.trace_cursor].cpu_binding == "cooler"
    assert max(range(len(trace)), key=lambda i: trace[i].cycle_cost) == step.trace_cursor


def test_the_rail_beat_is_prepare():
    state = simulate()[STEPS["one-line-to-the-processor"].trace_cursor]
    assert state.phase == "prepare" and state.cpu_binding == "rail"


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None and {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def test_the_question_precedes_the_signature_step_and_quotes_the_engine():
    ids = [s.id for s in TOUR.steps]
    (asking,) = [s for s in TOUR.steps if s.question is not None]
    assert ids.index(asking.id) == ids.index(SIGNATURE_STEP_ID) - 1
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    right = next(c for c in asking.question.choices if c.correct)
    assert right.text.startswith(f"{state.headroom_watts:g} W")


def test_endpoint_serves_every_level():
    client = TestClient(api)
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[1] != scripts[5]
