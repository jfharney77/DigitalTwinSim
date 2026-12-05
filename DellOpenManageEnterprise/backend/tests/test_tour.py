"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is OpenManage Enterprise's."""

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
IDRACS = {r.id for r in ANATOMY.regions if r.kind == "idrac"}
HOSTS = {r.id for r in ANATOMY.regions if r.kind == "server"}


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


def test_the_signature_step_is_the_drift_closing_at_the_window():
    """The narration and the trace say the same thing at the same moment:
    the last planned reboots have applied the staged updates, the servers
    match the baseline, and nothing restarted outside the window."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Window, second wave: drift closed on the servers"
    assert state.phase == "window" and state.window_open
    assert state.devices_actually_drifted == 0
    assert trace[step.trace_cursor - 1].devices_actually_drifted > 0
    assert state.unplanned_reboots == 0 and state.planned_reboots == 4
    assert state.updates_staged == 0
    # Not yet proven: the console's own count has not moved.
    assert state.devices_out_of_baseline > 0 and state.report_status == "stale"
    assert set(step.region_ids) == set(state.active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_frames_the_console_the_fleet_and_the_data_path():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in STEPS[SIGNATURE_STEP_ID].region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_proof_comes_after_the_signature():
    """The beat after the window is the fresh inventory, where the console's
    counter falls. The tour does not let the window stand as proof."""
    trace = simulate()
    order = list(STEPS)
    after = STEPS[order[order.index(SIGNATURE_STEP_ID) + 1]]
    assert after.id == "verify-do-not-assume"
    state = trace[after.trace_cursor]
    assert state.phase == "reinventory" and state.devices_out_of_baseline == 0
    assert IDRACS <= set(after.region_ids)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["the-reboot-is-the-cost"].trace_cursor
    assert trace[longest].phase == "window"


def test_a_host_is_lit_only_on_beats_where_it_reboots():
    trace = simulate()
    for step in TOUR.steps:
        state = trace[step.trace_cursor]
        down = {d.host_region for d in state.devices if d.power == "rebooting"}
        assert HOSTS & set(step.region_ids) == down, step.id


def test_the_report_beat_lights_no_server():
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    step = STEPS["report-finds-drift"]
    assert simulate()[step.trace_cursor].phase == "check"
    assert not ({"idrac", "server"} & {kinds[r] for r in step.region_ids})


def test_compliant_servers_are_not_lit_while_updates_are_sent_or_applied():
    trace = simulate()
    clean = {
        r for d in trace[5].devices if not d.drift
        for r in (d.host_region, d.idrac_region)
    }
    for step in TOUR.steps:
        if trace[step.trace_cursor].phase in ("stage", "window"):
            assert not (clean & set(step.region_ids)), step.id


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
    assert base["tour"]["steps"][0]["id"] == "one-console-many-servers"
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


def test_dells_kbs_are_named_where_the_tour_leans_on_them():
    """The reason to verify afterwards is sourced, not asserted."""
    script = STEPS["verify-do-not-assume"].script
    assert "000412381" in script


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/baseline?level=5").json()
    last = body["trace"][-1]
    assert last["unplannedReboots"] == 0
    assert last["devicesOutOfBaseline"] == 0
    assert last["reportStatus"] == "compliant"
    assert body["trace"][0]["devicesOutOfBaseline"] is None
    device = last["devices"][0]
    assert {"hostRegion", "idracRegion", "bmcRestarting", "downtimeMinutes"} <= set(device)
    assert {"needsHostReboot", "baselineVersion"} <= set(body["baseline"]["components"][0])
    assert body["introTitle"]
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path


# --- the question before the signature beat (spec 29) -------------------------

def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1, [s.id for s in asking]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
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
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_correct_choice_is_what_the_signature_trace_step_shows():
    """The correct choice is the console's stale count at the pinned trace step: it still reads 4 because its inventory predates the reboots."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    pinned = f"{state.label} {state.description}".lower()
    for phrase in ['still reads 4', 'inventory']:
        assert phrase in right.text.lower(), phrase
        assert phrase in pinned, phrase
    for phrase in ['a finished job is a claim', 'last inventory']:
        assert phrase in q.explanation.lower(), phrase
        assert phrase in pinned, phrase
    for wrong in (c for c in q.choices if not c.correct):
        assert wrong.text != right.text
