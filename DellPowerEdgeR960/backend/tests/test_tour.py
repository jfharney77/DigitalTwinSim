"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the R960's."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import OFFLINE_SOCKET, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}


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


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_interleaved_queries():
    """The narration and the trace say the same thing at the same moment:
    with memory interleaved one access in four is local, and the links, not
    the channels, set the bandwidth."""
    trace = simulate()
    assert SIGNATURE_STEP_ID == "most-of-it-is-remote"
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "interleaved"
    assert state.label == "Interleaved: one access in four is local"
    assert state.local_per_10k == 2500 and state.remote_per_10k == 7500
    assert state.remote_per_10k > state.local_per_10k
    assert state.latency_multiple == 1.525
    assert state.bandwidth_limiter == "interconnect"
    script = STEPS[SIGNATURE_STEP_ID].script
    for quoted in ("2,500", "7,500", "1.525", "160"):
        assert quoted in script, quoted


def test_the_signature_step_lights_every_socket_its_memory_and_the_links():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {KIND[r] for r in step.region_ids} == {"cpu", "memory", "interconnect"}
    assert len([r for r in step.region_ids if KIND[r] == "cpu"]) == 4
    assert len([r for r in step.region_ids if KIND[r] == "memory"]) == 8


def test_the_beat_after_the_signature_is_the_same_work_placed():
    trace = simulate()
    ids = list(STEPS)
    after = STEPS[ids[ids.index(SIGNATURE_STEP_ID) + 1]]
    assert after.id == "each-thread-beside-its-data"
    state = trace[after.trace_cursor]
    assert state.phase == "numa-aware" and state.latency_multiple == 1.07
    assert "socket-links" not in after.region_ids
    assert "1.07" in after.script and "281.6" in after.script


def test_no_beat_lights_a_region_the_trace_has_dark():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beat = STEPS["sixty-four-dimms-train"]
    assert longest == beat.trace_cursor
    assert {KIND[r] for r in beat.region_ids} == {"cpu", "memory"}


def test_the_node_beat_lights_exactly_one_node():
    beat = STEPS["one-memory-four-nodes"]
    assert set(beat.region_ids) == {"cpu-1", "dimm-1a", "dimm-1b"}
    assert simulate()[beat.trace_cursor].phase == "boot"


def test_the_service_beat_leaves_the_offline_socket_dark():
    trace = simulate()
    beat = STEPS["a-quarter-goes-with-the-socket"]
    state = trace[beat.trace_cursor]
    assert state.phase == "service" and state.sockets_online == 3
    off = {f"cpu-{OFFLINE_SOCKET}", f"dimm-{OFFLINE_SOCKET}a", f"dimm-{OFFLINE_SOCKET}b"}
    assert not off & set(beat.region_ids)
    assert len(beat.region_ids) == 9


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
    assert base["tour"]["steps"][0]["id"] == "four-sockets-one-box"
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
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_illustrative_figures_are_labelled():
    """Whenever the narration quotes the latency ratio, a latency multiple
    or the link-limited bandwidth, it says the figure is illustrative (an
    example, at level 1), at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if re.search(r"1\.7\b|1\.525|1\.07|160|40 GB/s", text):
                assert "illustrative" in text or "example" in text, (level, s["id"])


def test_no_script_states_a_wattage_a_price_or_a_duration():
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            assert not re.search(r"\d\s?(W|kW|watts|seconds|minutes|hours)\b|[$]", s["script"]), s["id"]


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
    """Striped over four nodes, one access in four is local."""
    phrase = "one access in four"
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    assert phrase in f"{state.label} {state.description}"
    assert phrase in right.text
    assert phrase in q.explanation
    for wrong in (c for c in q.choices if not c.correct):
        assert phrase not in wrong.text
    assert state.local_per_10k * 4 == state.accesses_per_10k
