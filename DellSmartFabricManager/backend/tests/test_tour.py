"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is SmartFabric Manager's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import SWITCHES, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}
MANAGER_KINDS = {"blueprint", "intent", "derive", "validate", "deploy", "monitor", "integration"}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_cabling_checked_before_anything_is_pushed():
    """The narration and the trace say the same thing at the same moment:
    every link has been read, two are crossed, and nothing has been pushed."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Cabling validated against the blueprint: two links are crossed"
    assert state.phase == "validate"
    assert (state.links_matching, state.links_mismatched) == (6, 2)
    assert trace[step.trace_cursor - 1].links_mismatched is None
    assert state.config_lines_pushed == 0 and not state.deploy_allowed
    assert state.miscabled_links_carrying_traffic == 0
    assert state.switches_configured_by_hand == 0
    assert set(step.region_ids) == set(state.active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_is_the_longest_stage_and_the_longest_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    durations = [s.duration_ms for s in TOUR.steps]
    assert max(durations) == STEPS[SIGNATURE_STEP_ID].duration_ms
    assert durations.count(max(durations)) == 1


def test_the_signature_frames_the_manager_the_road_and_every_switch():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in STEPS[SIGNATURE_STEP_ID].region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_fix_comes_after_the_signature_and_lights_no_software():
    """The beat after the catch is the one thing the manager cannot do."""
    trace = simulate()
    order = list(STEPS)
    after = STEPS[order[order.index(SIGNATURE_STEP_ID) + 1]]
    assert after.id == "software-cannot-move-a-cable"
    state = trace[after.trace_cursor]
    assert state.phase == "recable" and state.cables_moved_by_hand == 2
    assert {KIND[r] for r in after.region_ids} == {"leaf"}


def test_the_push_beat_comes_only_after_a_passed_validation():
    trace = simulate()
    step = STEPS["read-again-then-pushed"]
    state = trace[step.trace_cursor]
    assert state.phase == "deploy" and state.validation_status == "passed"
    assert state.config_lines_pushed == state.config_lines_derived == 90
    assert trace[step.trace_cursor - 1].phase == "revalidate"


def test_the_traffic_beat_lights_no_manager_region():
    trace = simulate()
    step = STEPS["built-and-not-in-it"]
    assert trace[step.trace_cursor].phase == "fabric"
    kinds = {KIND[r] for r in step.region_ids}
    assert not (kinds & MANAGER_KINDS) and "mgmtnet" not in kinds
    assert set(SWITCHES) <= set(step.region_ids)


def test_every_beat_lights_what_the_trace_lights_or_less():
    """A beat never claims activity the trace step it pins does not have."""
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_unpublished_integration_is_never_spotlit():
    for step in TOUR.steps:
        assert "integrations" not in step.region_ids, step.id


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "manager-beside-the-fabric"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    assert base["mapWidth"] == ANATOMY.width
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
        assert all(text.strip() for text in scripts[level])
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def _overlap(cam, r) -> float:
    w = min(cam.x + cam.w, r.x + r.w) - max(cam.x, r.x)
    h = min(cam.y + cam.h, r.y + r.h) - max(cam.y, r.y)
    return max(w, 0) * max(h, 0)


def test_every_lit_region_is_on_camera():
    """A beat never spotlights something the camera cannot see: at least a
    fifth of every lit region sits inside the frame."""
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_tour_says_what_is_the_twins_reading():
    """The gate is this twin's reading of a feature Dell names, and the
    tour says so where it leans on it."""
    assert "this twin's reading" in STEPS[SIGNATURE_STEP_ID].script
    assert "illustrative" in STEPS["the-intent-stays"].script


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/intent?level=5").json()
    last = body["trace"][-1]
    assert last["switchesConfiguredByHand"] == 0
    assert last["miscabledLinksCarryingTraffic"] == 0
    assert last["validationStatus"] == "passed"
    assert last["leavesOneFailureFromIsolation"] == 0
    assert body["trace"][0]["linksMismatched"] is None
    link = last["links"][0]
    assert {"leafPort", "blueprintSpine", "cabledPort", "observedSpine", "carrying"} <= set(link)
    switch = last["switches"][0]
    assert {"linesDerived", "linesPushed", "linesTyped"} <= set(switch)
    assert len(body["intent"]["values"]) == 9
    assert set(body["intent"]["configs"]) == set(SWITCHES)
    assert body["introTitle"]
    anatomy = client.get("/api/anatomy").json()
    assert len(anatomy["links"]) == 8 and "spinePort" in anatomy["links"][0]
    for path in ("/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path


# --- the question before the signature step (spec 29) ----------------------


def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1, [s.id for s in asking]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    """So the signature beat is the answer the reader just committed to."""
    ids = [s.id for s in TOUR.steps]
    assert ids.index(_asking().id) == ids.index(SIGNATURE_STEP_ID) - 1


def test_the_question_is_authored_at_one_three_and_five():
    reg = registry()
    q = _asking().question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        variants = reg.get(text)
        assert variants is not None, f"not wrapped in L(): {text!r}"
        assert {1, 3, 5} <= set(variants), (text, sorted(variants))
        assert len(variants[1]) > len(variants[5]), text


def test_the_endpoint_serves_the_question_at_every_level():
    client = TestClient(api)
    step_id = _asking().id
    seen = {}
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        asking = [s for s in steps if s["question"] is not None]
        assert [s["id"] for s in asking] == [step_id]
        q = asking[0]["question"]
        assert [c["correct"] for c in q["choices"]] == [c.correct for c in _asking().question.choices]
        assert q["prompt"].strip() and q["explanation"].strip()
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_claim_the_signature_step_makes():
    """On crossed cables the derived sessions would come up, which is why the check comes first."""
    phrase = "would come up"
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    assert phrase in f"{state.label} {state.description}"
    assert phrase in right.text
    assert phrase in q.explanation
    for wrong in (c for c in q.choices if not c.correct):
        assert phrase not in wrong.text
