"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the PowerEdge R770AP's."""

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
SLOTS = {r.id for r in ANATOMY.regions if r.kind == "dimm"}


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


def test_the_signature_step_has_its_name():
    assert SIGNATURE_STEP_ID == "per-socket-not-per-core"


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values()) == 1


def test_the_signature_step_is_the_trained_step_making_the_same_claim():
    """The narration and the trace make the same claim at the same moment:
    1.5 times the R770 a socket, the same a core."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "train"
    assert state.label == "Trained at 6,400 MT/s: 1.5 times the R770 a socket, the same a core"
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{state.peak_gbps_per_socket} GB/s" in script
    assert f"{state.gbps_per_core:.2f} GB/s" in script
    assert f"{state.r770_gbps_per_core:.2f}" in script
    assert "409.6" in script


def test_the_signature_step_lights_and_frames_every_slot():
    step = STEPS[SIGNATURE_STEP_ID]
    assert SLOTS <= set(step.region_ids)
    assert set(step.region_ids) - SLOTS == {"cpu-1", "cpu-2"}
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_is_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert STEPS[SIGNATURE_STEP_ID].duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_each_beat_points_at_the_step_it_describes():
    trace = simulate()
    expect = {
        "every-slot-is-a-channel": ("populate", 24),
        "the-r770s-channel-count": ("populate", 16),
        "where-cores-stop-helping": ("scale", 24),
        "not-on-the-spec-sheet": ("mrdimm-ghost", 24),
    }
    for step_id, (phase, dimms) in expect.items():
        state = trace[STEPS[step_id].trace_cursor]
        assert (state.phase, state.dimms_installed) == (phase, dimms), step_id
    assert trace[STEPS["where-cores-stop-helping"].trace_cursor].cores_active == 128
    assert trace[STEPS["not-on-the-spec-sheet"].trace_cursor].counterfactual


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


def test_bandwidth_is_called_a_ceiling_or_estimate_wherever_it_is_quoted():
    client = TestClient(api)
    for level in (1, 3):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if "GB/s" in text or "gigabytes a second" in text:
                assert any(w in text for w in ("ceiling", "at most", "estimate", "counterfactual", "what-if")), (level, s["id"])


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-sockets-two-units"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    assert base["mapWidth"] == ANATOMY.width
    assert base["tour"]["photos"] == []
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
        assert all(text.strip() for text in scripts[level])
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def test_memory_endpoint_serves_the_trace_and_its_tables():
    client = TestClient(api)
    body = client.get("/api/memory?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert [r["id"] for r in body["table"]] == ["r770", "r770ap", "mrdimm"]
    assert body["table"][-1]["basis"] == "counterfactual"
    assert {e["name"] for e in body["estimates"]} >= {"B_CORE_GBPS", "ETA", "AVX_CLOCK_GHZ"}
    numbers = lambda b: [  # noqa: E731
        {k: v for k, v in s.items() if k not in ("description", "label")} for s in b["trace"]
    ]
    assert numbers(body) == numbers(client.get("/api/memory?level=5").json())


# --- The question (spec 29) -------------------------------------------------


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


def test_the_correct_choice_is_the_per_core_figure_the_signature_step_reaches():
    q = _asking().question
    trace = simulate()
    full = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    correct = next(c for c in q.choices if c.correct)
    assert f"{full.gbps_per_core:.2f} GB/s" in correct.text
    assert f"{full.peak_gbps_per_socket} GB/s" in q.prompt
    assert f"{full.r770_gbps_per_core:.2f}" in q.prompt
    for wrong in (c for c in q.choices if not c.correct):
        assert f"{full.gbps_per_core:.2f}" not in wrong.text
