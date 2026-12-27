"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the arm's."""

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
BOXES = {r.id: r for r in ANATOMY.regions}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
        photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_id_is_the_one_the_docs_list():
    assert SIGNATURE_STEP_ID == "the-spring-sets-the-range"


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())
    assert steps[1].layer_reveal > steps[0].layer_reveal, "the second beat peels"


def test_the_signature_step_pins_the_tension_being_set():
    """Narration and trace agree at the same moment: the tension has just
    been set to the monitor's weight and the drift has stopped."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "tension"
    assert trace[i].label == "Tension set for 4.49 kg: the monitor stays where it is left"
    assert (trace[i - 1].monitors_drifting, trace[i].monitors_drifting) == (1, 0)
    left = trace[i].arms[0]
    assert left.setting_kg == left.mass_kg == 4.49 and left.drift == "holds"
    for claim in ("4.55 to 1", "2.2 to 10 kg", "weakest setting still lifts", "strongest lets it sink"):
        assert claim in trace[i].description, claim
        assert claim in STEPS[SIGNATURE_STEP_ID].script, claim


def test_the_signature_step_frames_the_screw_the_spring_the_arm_and_the_load():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    parts = ["tension", "spring", "upper-arm", "monitor"]
    for rid in parts:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(parts) == set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_drifting_beat_comes_just_before_the_signature():
    ids = list(STEPS)
    assert ids.index("the-monitor-floats-up") == ids.index(SIGNATURE_STEP_ID) - 1
    before = simulate()[STEPS["the-monitor-floats-up"].trace_cursor]
    assert before.monitors_drifting == 1 and before.arms[0].drift == "rises"


def test_the_longest_stage_gets_the_signature_beat():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.count(max(costs)) == 1
    assert costs.index(max(costs)) == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert STEPS[SIGNATURE_STEP_ID].duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_lit_regions_are_lit_in_the_trace_at_that_step():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_each_beat_is_pinned_to_the_step_that_makes_its_claim():
    trace = simulate()
    at = {sid: trace[s.trace_cursor] for sid, s in STEPS.items()}
    assert at["two-arms-one-clamp"].monitors_mounted == 0
    assert at["the-same-at-every-height"].phase == "swing"
    assert at["forward-loads-the-clamp"].phase == "reach"
    assert round(at["forward-loads-the-clamp"].pole_moment_nm, 1) == 59.2
    assert at["too-heavy-for-the-setting"].arms[0].drift == "sinks"
    assert round(at["the-top-of-the-range"].pole_moment_nm, 1) == 118.7
    assert at["refused-on-size"].offered.verdict == "out"


def test_every_number_a_script_quotes_is_the_traces():
    scripts = {sid: s.script for sid, s in STEPS.items()}
    assert "59.2 N·m" in scripts["forward-loads-the-clamp"]
    assert "118.7 N·m" in scripts["the-top-of-the-range"] and "1.19 kN" in scripts["the-top-of-the-range"]
    assert "±0.41 kg" in scripts["the-same-at-every-height"]
    trace = simulate()
    assert round(trace[1].arms[0].net_torque_nm, 1) == 6.2
    assert round(trace[7].arms[0].net_torque_nm, 1) == -13.5
    assert "13.5" in scripts["too-heavy-for-the-setting"]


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
    assert base["tour"]["steps"][0]["id"] == "two-arms-one-clamp"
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


def test_any_beat_that_names_the_spring_says_whose_model_it_is():
    """At every level, a beat that explains the spring or counterbalance says
    it is the twin's model and not Dell's description."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if s["id"] == SIGNATURE_STEP_ID:
                assert "twin's" in s["script"], level
                assert "Dell" in s["script"], level


def test_any_beat_that_gives_a_clamp_load_says_it_rests_on_estimates():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if "N·m on the clamp" in text or "newton-metres" in text or "clamp moment" in text:
                assert "estimate" in text, (level, s["id"])
    for level in (1, 3):
        steps = {s["id"]: s["script"] for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]}
        for sid in ("forward-loads-the-clamp", "the-top-of-the-range"):
            assert "desk" in steps[sid] and ("does not say" in steps[sid] or "no claim" in steps[sid] or "does not claim" in steps[sid])


def test_mount_endpoint_serves_the_trace_and_its_tables():
    client = TestClient(api)
    body = client.get("/api/mount?level=1").json()
    state = body["trace"][6]
    for key in ("monitorsMounted", "monitorsHolding", "monitorsDrifting", "settled",
                "poleMomentNm", "monitorMomentNm", "armMomentNm", "clampForceN",
                "deskMm", "arms", "focus", "offered", "elapsedMs", "cycleCost",
                "activeRegions"):
        assert key in state, key
    assert (state["monitorsMounted"], state["monitorsDrifting"]) == (2, 0)
    left = state["arms"][0]
    for key in ("massKg", "settingKg", "setting", "anchorOffset", "thetaDeg", "reachM",
                "weightTorqueNm", "springTorqueNm", "netTorqueNm", "holdBandKg",
                "drift", "curve", "monitor"):
        assert key in left, key
    assert set(left["curve"][0]) == {"thetaDeg", "weightNm", "springNm"}
    assert (body["loadMinKg"], body["loadMaxKg"]) == (2.2, 10.0)
    assert round(body["swingDeg"], 1) == 32.1
    assert [f["model"] for f in body["fits"]][0] == "U2724D"
    assert {"sizeLimitsDisagree", "panelKg", "diagonalIn", "sourceUrl", "readOn", "kgConverted"} <= set(body["fits"][0])
    assert "not Dell's stated design" in body["mechanismNote"]
    assert "the twin does not say" in body["deskNote"]
    assert body["introTitle"] and body["intro"]
    assert body["trace"][-1]["offered"]["model"] == "AW3926QW"


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/mount?level=9").status_code == 422


def test_the_tour_carries_no_photographs():
    """None are licensed."""
    assert TOUR_RESPONSE.tour.photos == []
    assert app.tour.PHOTO_REGIONS == {}
    assert all(s.photo_id is None for s in TOUR.steps)


# --- the question (spec 29) -------------------------------------------------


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


def test_the_answer_is_what_the_trace_does_next():
    """The correct choice is "stays put at every height"; the trace holds at
    level on the signature step and at both ends of travel on the two after."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "every height" in right.text
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    held = [trace[i], trace[i + 1], trace[i + 2]]
    assert [s.arms[0].drift for s in held] == ["holds"] * 3
    assert len({round(s.arms[0].theta_deg) for s in held}) == 3
    assert trace[_asking().trace_cursor].arms[0].drift == "rises"
    assert "not Dell's stated design" in q.explanation
