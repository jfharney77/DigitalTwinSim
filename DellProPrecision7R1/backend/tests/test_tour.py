"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the rack workstation's."""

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
DESK = {r.id for r in ANATOMY.regions if r.zone == "desk"}
BOXES = {r.id: r for r in ANATOMY.regions}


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
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_long_job():
    """Narration and trace agree at the same moment: the GPU is at its full
    rating, the rack is at its peak, and the desk draws none of it."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == "The long job — 300 W and full fans, in another room"
    assert trace[i].phase == "render" and trace[i].gpu_load_percent == 100
    assert trace[i].rack_watts == max(s.rack_watts for s in trace)
    assert trace[i].workstation_watts_at_desk == 0
    assert trace[i].project_data_at_desk_gb == 0


def test_the_signature_step_shows_the_gpu_and_the_empty_desk_and_lights_only_the_rack():
    """The camera holds the space under the desk and the graphics card in
    one frame; the card is lit, the space is not."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("tower-space", "link", "gpu", "fans"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert {"gpu", "fans"} <= set(step.region_ids)
    assert not DESK & set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_is_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_link_drop_gets_a_beat_and_the_link_is_dark_in_it():
    trace = simulate()
    step = STEPS["the-link-drops"]
    assert trace[step.trace_cursor].phase == "drop"
    assert "link" not in step.region_ids, "a dropped link must not be lit"
    assert "gpu" in step.region_ids, "the job must be seen to carry on"


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


def test_vpro_is_lit_on_exactly_one_beat():
    assert [s.id for s in TOUR.steps if "vpro" in s.region_ids] == ["woken-from-elsewhere"]


def test_the_space_under_the_desk_is_never_lit():
    for step in TOUR.steps:
        assert "tower-space" not in step.region_ids, step.id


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
    assert base["tour"]["steps"][0]["id"] == "desk-and-rack"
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
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = BOXES[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_gaps_are_stated_where_the_claim_is_made():
    """At the standard level the signature beat says the watts are
    illustrative and that Dell publishes no noise figure; the 1:1 claim and
    the 64 TB maximum are attributed to Dell where they appear."""
    sig = STEPS[SIGNATURE_STEP_ID].script
    assert "illustrative" in sig and "Dell publishes no noise figure" in sig
    assert "Dell describes" in STEPS["one-user-one-machine"].script
    assert "Dell states" in STEPS["project-stays-in-the-rack"].script


def test_related_twins_are_named():
    text = " ".join(s.script for s in TOUR.steps)
    assert "DellThinClient" in text and "DellProMaxTowerT2" in text


def test_session_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/session?level=1").json()
    job = body["trace"][6]
    for key in ("projectDataAtDeskGb", "projectDataInRackGb",
                "workstationWattsAtDesk", "rackWatts", "gpuLoadPercent",
                "fanPercent", "jobProgressPercent", "deskFrameMb",
                "pixelsDownMbps", "inputUpKbps", "roundTripMs",
                "interactivePausedSeconds", "sessionStatus", "linkUp",
                "hostPowered", "usersOnHost", "cycleCost"):
        assert key in job, key
    assert job["workstationWattsAtDesk"] == 0 and job["rackWatts"] > 400
    assert body["psuWatts"] == 800.0
    assert all(s["projectDataAtDeskGb"] == 0 for s in body["trace"])
    assert all(s["workstationWattsAtDesk"] == 0 for s in body["trace"])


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
        assert q["prompt"].strip() and q["explanation"].strip()
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_zero_at_the_desk():
    """The correct choice says nothing changes at the desk, and the pinned
    trace step's own ledger line says the same in the same words."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("Nothing")
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    for text in (right.text, q.explanation, state.description):
        assert "workstation watts at desk reads 0" in text
    assert "in another room" in state.label
