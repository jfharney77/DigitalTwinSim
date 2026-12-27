"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Area-51's."""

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
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_peak_step():
    """The narration and the trace make the same claim at the same moment:
    the card at its limit, seven fans in, none out, intake equal to exhaust."""
    from app.engine import GPU_PEAK_W, INTAKE_FANS

    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "peak"
    assert state.label == "Peak — card at its limit, seven fans in, none out"
    assert state.gpu_watts == GPU_PEAK_W
    assert (state.intake_fans_running, state.exhaust_fans) == (INTAKE_FANS, 0)
    assert state.intake_cfm == state.exhaust_cfm > 0
    assert state.unfiltered_intake_cfm == 0 and state.pressure_pa > 0
    assert trace[i - 1].heat_watts < state.heat_watts


def test_the_signature_script_quotes_the_engines_numbers():
    """Every figure the signature beat speaks is one the engine computes."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        assert str(state.intake_cfm) in script, level
        assert str(state.heat_watts) in script, level
        assert " 0" in script, level
        if level >= 3:
            assert str(state.rear_vent_cfm) in script and str(state.slot_vent_cfm) in script
            assert str(state.pressure_pa) in script


def test_the_signature_step_frames_every_fan_and_every_vent():
    step = STEPS[SIGNATURE_STEP_ID]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    for kind in ("fan", "filter", "vent"):
        assert {r for r, k in kinds.items() if k == kind} <= set(step.region_ids), kind
    assert {"gpu", "cpu"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["minutes-not-seconds"].trace_cursor
    assert trace[longest].phase == "soak"


def test_the_rear_beat_lights_only_the_vents():
    trace = simulate()
    step = STEPS["no-fan-at-the-back"]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    assert {kinds[r] for r in step.region_ids} == {"vent"}
    assert trace[step.trace_cursor].phase == "idle"
    assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions)


def test_the_radiator_beat_is_the_load_step():
    trace = simulate()
    step = STEPS["the-radiator-breathes-in"]
    assert trace[step.trace_cursor].phase == "load"
    assert {"fans-top", "radiator", "cpu"} <= set(step.region_ids)
    assert "gpu" not in step.region_ids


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


def test_dells_claims_are_labelled_as_dells():
    """The airflow, temperature and noise percentages are Dell's; any beat
    that quotes them says whose they are."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if "45" in text or "quiet" in text:
                assert "Dell" in text, (level, s["id"])


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-case-seen-from-the-side"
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


def test_airflow_endpoint_serves_the_trace_and_the_layouts():
    client = TestClient(api)
    body = client.get("/api/airflow?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["exhaustFans"] == 0 for s in body["trace"])
    assert all(s["unfilteredIntakeCfm"] == 0 for s in body["trace"])
    assert all(s["intakeCfm"] == s["exhaustCfm"] for s in body["trace"])
    assert {"frontCfm", "bottomCfm", "topCfm", "rearVentCfm", "slotVentCfm",
            "pressurePa", "heatWatts", "exhaustRiseC", "fanPercent",
            "intakeFansRunning"} <= set(body["trace"][0])
    assert any(r["built"] for r in body["layouts"])
    assert any(not r["positive"] for r in body["layouts"])
    assert {"fanInCfm", "fanOutCfm", "passiveOutCfm", "unfilteredInCfm"} <= set(body["layouts"][0])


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


def test_the_answer_is_the_balance_the_signature_step_asserts():
    """The correct choice quotes the peak balance the trace computes: intake
    equals exhaust, through vents with no fan, and nothing unfiltered."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.intake_cfm == state.exhaust_cfm
    assert (state.exhaust_fans, state.unfiltered_intake_cfm) == (0, 0)
    assert right.text.count(f"{state.intake_cfm} CFM") == 2
    assert "fanless" in right.text
    for text in registry()[q.explanation].values():
        assert f"{state.rear_vent_cfm}" in text and f"{state.slot_vent_cfm}" in text
        assert f"{state.pressure_pa} Pa" in text
