"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the R570's."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import outcome, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.presets import SCENARIOS, scenario_id
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}
TRACE = simulate()


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        TRACE,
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
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0
    assert not TOUR.photos, "no photographs are licensed for this twin"


def test_the_signature_step_is_named_and_pins_the_server_opened_by_memory():
    """The narration and the trace say the same thing at the same moment:
    this is the step on which a second server opens because memory ran out,
    with cores stranded on the first."""
    assert SIGNATURE_STEP_ID == "memory-runs-out-first"
    step = STEPS[SIGNATURE_STEP_ID]
    state = TRACE[step.trace_cursor]
    assert state.label == "db-05 opens server 2: memory ran out first"
    assert step.title == "Memory runs out first"
    assert state.opened_by == "memory" and state.server_count == 2
    before = TRACE[step.trace_cursor - 1]
    assert before.server_count == 1 and before.opened_by is None
    first = state.servers[0]
    assert first.used_memory_gb == first.memory_limit_gb
    assert first.used_cores < first.core_limit
    assert state.stranded_cores == first.core_limit - first.used_cores == 80
    assert "80 cores stranded" in step.script


def test_the_signature_step_lights_the_memory_and_frames_the_processor_too():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {KIND[r] for r in step.region_ids} == {"memory"}
    assert set(step.region_ids) == {r.id for r in ANATOMY.regions if r.kind == "memory"}
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    # The idle processor is on camera, dark, between the two lit banks.
    for rid in [*step.region_ids, "cpu"]:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_beat_before_pins_the_full_server():
    beat = STEPS["first-server-fills"]
    state = TRACE[beat.trace_cursor]
    assert beat.trace_cursor == STEPS[SIGNATURE_STEP_ID].trace_cursor - 1
    server = state.servers[0]
    assert (server.workloads, server.used_cores, server.used_memory_gb) == (4, 64, 1024)
    assert "64 of 144 cores" in beat.script and "1,024 of 1,024 GB" in beat.script


def test_the_comparison_beat_quotes_the_engine():
    """Four servers by memory on E-cores, three by cores on P-cores: read
    from the engine, and said in the script."""
    beat = STEPS["same-fleet-other-processor"]
    state = TRACE[beat.trace_cursor]
    assert state.phase == "packed"
    p = outcome(SCENARIOS[scenario_id("memory-heavy", "p-core-86", "single-800")])
    assert (state.server_count, p.server_count) == (4, 3)
    assert p.binding == "cores"
    assert {s.opened_by for s in state.servers[1:]} == {"memory"}
    assert f"Packed: {state.server_count} servers" in beat.script
    assert f"{state.stranded_cores} of {state.bought_cores} cores stranded" in beat.script
    assert f"{p.server_count} servers, opened by cores" in beat.script


def test_the_last_beat_pins_the_dark_fleet():
    beat = TOUR.steps[-1]
    state = TRACE[beat.trace_cursor]
    assert state.phase == "outcome" and beat.trace_cursor == len(TRACE) - 1
    assert state.servers_dark == state.server_count == 4
    assert state.workloads_offline == 22
    assert "4 servers are dark" in beat.script and "22 workloads are offline" in beat.script
    assert set(beat.region_ids) == {"psu-1", "psu-2"}


def test_the_purchase_beat_states_dells_arithmetic():
    beat = STEPS["three-positions-one-supply"]
    assert 3 * 350 == 1050 and "1,050 W" in beat.script and "800 W" in beat.script
    assert {r for r in beat.region_ids if KIND[r] == "accelerator"} == {
        "accel-1", "accel-2", "accel-3"
    }
    # The blank bay is on camera but not lit: the default build has one supply.
    assert "psu-1" in beat.region_ids and "psu-2" not in beat.region_ids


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
    assert base["tour"]["steps"][0]["id"] == "one-socket-from-above"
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


def test_illustrative_workloads_are_labelled():
    """The beat that introduces the workloads' sizes says they are
    illustrative, at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        text = next(s for s in body["tour"]["steps"] if s["id"] == "first-server-fills")["script"]
        assert re.search(r"illustrat", text), level


def test_no_em_dashes_in_the_narration():
    client = TestClient(api)
    for level in (1, 3, 5):
        assert "—" not in client.get(f"/api/tour?level={level}").text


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


def test_the_answer_is_a_second_server_because_memory_is_full():
    """The correct choice is what the pinned trace step does, and the
    question's numbers are the next workload's."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = TRACE[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.opened_by == "memory" and state.target_server == 2
    assert right.text.startswith("On a second server") and "no memory" in right.text
    w = state.workload
    assert f"{w.vcpus} vCPUs and {w.memory_gb} GB" in q.prompt
    assert "80 cores free" in q.prompt
    assert "opened by memory" in q.explanation
    assert "sixteen 64 GB modules" in q.explanation


# --- The bound beat (DCI-274) ----------------------------------------------


def test_the_bound_beat_proves_the_packed_count_with_the_bound_module():
    """Between the packed comparison and the lost feed, on the packed step:
    the default fleet's four servers equal the volume bound on memory, read
    from ``app.bounds``, and the spec's six appears as the inference case."""
    from app.bounds import BOUND_ROWS, bound_row
    from app.presets import DEFAULT_SCENARIO

    ids = list(STEPS)
    beat = STEPS["four-is-the-fewest"]
    assert ids.index(beat.id) == ids.index("same-fleet-other-processor") + 1
    assert ids.index(beat.id) == ids.index("one-feed-lost") - 1
    state = TRACE[beat.trace_cursor]
    assert state.phase == "packed"
    row = bound_row(DEFAULT_SCENARIO)
    assert (row.packed_servers, row.bound_servers, row.bound_kind, row.bound_resource) == (
        4, 4, "volume", "memory")
    assert row.proved_fewest and state.server_count == row.packed_servers
    assert {KIND[r] for r in beat.region_ids} == {"memory"}
    assert set(beat.region_ids) <= set(state.active_regions)
    assert "3,840 GB" in beat.script and "3,072" in beat.script
    assert "no packing can use fewer than 4" in beat.script
    assert all(r.proved_fewest for r in BOUND_ROWS) and "72 of 72" in beat.script
    big = {(r.volume_servers, r.bound_servers, r.bound_resource)
           for r in BOUND_ROWS if r.bound_kind == "big-item"}
    assert big == {(4, 6, "power")}
    assert "the totals say 4 and the big-item bound on watts says 6" in beat.script
    assert "not Dell sizing guidance" in beat.script
