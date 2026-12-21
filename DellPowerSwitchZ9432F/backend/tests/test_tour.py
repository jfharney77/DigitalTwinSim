"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Z9432F-ON's."""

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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_optics_check():
    """The narration and the trace say the same thing at the same moment:
    on I/O-to-PSU airflow four 20 W optics fit, 500 W in all, none refused."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.label == "32 optics checked against the airflow: four at 20 W fit, 500 W in all"
    assert state.phase == "optics"
    assert (state.optics_watts, state.optics_over_budget, state.reverse_airflow_over_budget) == (500, 0, 4)
    assert trace[i - 1].optics_watts == 0
    script = STEPS[SIGNATURE_STEP_ID].script
    for words in ("500 W", "20 W", "15 W", "0 refused", "4 refused", "I/O to PSU"):
        assert words in script, words
    assert "ports" in STEPS[SIGNATURE_STEP_ID].region_ids


def test_the_links_beat_quotes_the_trace():
    step = STEPS["a-third-of-the-watts"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "links" and state.links_up == 32 and state.link_gbps == 12_800
    assert "12,800" in step.script and "500 W" in step.script and "35.6%" in step.script


def test_the_fan_beat_pins_the_fan_fault_and_leaves_the_dead_fan_dark():
    step = STEPS["six-fans-are-enough"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "fanfault" and state.fans_ok == 6 and state.cooling_within_rating
    assert "fan-4" not in step.region_ids and len(step.region_ids) == 6


def test_the_supply_beat_pins_the_supply_fault_and_names_low_line():
    step = STEPS["a-spare-supply-on-high-line"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "psufault" and state.switch_on and state.links_up == 32
    assert "non-redundant" in step.script and step.region_ids == ["psu-1"]


def test_no_beat_lights_a_region_the_trace_step_does_not():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


def _overlap(cam, r) -> float:
    w = min(cam.x + cam.w, r.x + r.w) - max(cam.x, r.x)
    h = min(cam.y + cam.h, r.y + r.h) - max(cam.y, r.y)
    return max(w, 0) * max(h, 0)


def test_every_lit_region_is_on_camera():
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_question_is_answered_by_the_signature_step():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1
    ids = [s.id for s in TOUR.steps]
    assert ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    right = next(c for c in asking[0].question.choices if c.correct)
    assert "500 W" in right.text
    reg = registry()
    q = asking[0].question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "one-rack-unit"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]
    assert max(layer_map(ANATOMY).values()) == 1


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/optics?level=5").json()
    assert body["arithmetic"]["portSumGbps"] == 12_800
    assert all(s["opticsOverBudget"] == 0 for s in body["trace"])
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels", "/api/scenarios"):
        assert client.get(path).status_code == 200, path
