"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is MIG's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import ACTOR, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import PLANT_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
PLANT = {r.id for r in ANATOMY.regions if r.kind in PLANT_KINDS}
STRIPS = {r.id for r in ANATOMY.regions if r.kind in ("host", "power", "cooling")}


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


def test_the_signature_id_is_the_one_the_course_keys_on():
    assert SIGNATURE_STEP_ID == "sliced-in-hardware"


def test_six_to_nine_beats_shared_parts_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_fault():
    """The narration and the trace say the same thing at the same moment:
    instance 2 is down, the other three deliver what they delivered before,
    and no neighbour is disturbed, while the counterfactual disturbs
    three."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "fault"
    assert state.label == "Instance 2 faults; three neighbours are unchanged"
    assert state.instance_phases == ["running", "faulted", "running", "running"]
    assert state.neighbours_disturbed == 0
    assert state.cf_neighbours_disturbed == 3
    for idx in (1, 3, 4):
        assert state.delivered_units[idx - 1] == trace[i - 1].delivered_units[idx - 1]
        assert state.delivered_units[idx - 1] == trace[i - 2].delivered_units[idx - 1]


def test_the_signature_step_lights_the_three_surviving_lanes():
    """Exactly the per-instance regions the trace has active, so the eye
    goes to the neighbours; nothing of instance 2; the whole map in frame;
    the deepest layer open; the longest beat."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert set(step.region_ids) == set(state.active_regions) - PLANT
    assert not any(r.endswith(f"-i{ACTOR}") for r in step.region_ids)
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_shared_beat_lights_the_whole_plant_and_only_the_plant():
    trace = simulate()
    step = STEPS["what-stays-shared"]
    assert set(step.region_ids) == PLANT
    state = trace[step.trace_cursor]
    assert state.phase == "enable" and state.mig_enabled
    assert state.memory_slices_allocated == 0


def test_the_ledger_beat_pins_the_closed_ledger():
    trace = simulate()
    step = STEPS["the-ledger-closes"]
    state = trace[step.trace_cursor]
    assert state.phase == "partition"
    assert (state.memory_slices_allocated, state.sm_slices_allocated) == (8, 7)
    assert state.memory_gb_allocated == 80
    kinds = {r.kind for r in ANATOMY.regions if r.id in step.region_ids}
    assert kinds == {"memory", "compute"}
    assert len(step.region_ids) == 8


def test_the_tenant_beat_lights_one_whole_lane():
    step = STEPS["a-small-gpu-of-its-own"]
    assert {r.rpartition("-")[2] for r in step.region_ids} == {"i1"}
    assert len(step.region_ids) == 4
    assert simulate()[step.trace_cursor].phase == "running"


def test_the_longest_stage_gets_a_beat_and_it_is_the_cost():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["cannot-borrow"]
    assert longest == step.trace_cursor
    assert trace[longest].idle_capacity_stranded_percent == 30.0
    assert step.trace_cursor < STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_limits_beat_stays_on_the_fault_and_lights_only_shared_strips():
    step = STEPS["what-the-walls-do-not-cover"]
    assert step.trace_cursor == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert set(step.region_ids) == STRIPS


def test_no_beat_lights_a_region_the_trace_has_dark():
    """The tour never shows something on that the engine says is off."""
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


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "one-gpu-many-users"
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


def test_the_slice_endpoint_serves_the_trace_and_the_counterfactual():
    client = TestClient(api)
    body = client.get("/api/slice").json()
    trace = body["trace"]
    assert len(trace) == len(simulate())
    assert body["introTitle"] and body["intro"]
    fault = next(s for s in trace if s["phase"] == "fault")
    assert fault["neighboursDisturbed"] == 0
    assert fault["cfNeighboursDisturbed"] == 3
    sweep = next(s for s in trace if s["phase"] == "saturate")
    assert sweep["idleCapacityStrandedPercent"] == 30.0
    assert sweep["cfIdleCapacityStrandedPercent"] == 0.0
    assert sweep["cfDeliveredUnits"] == [96, 480, 96, 28]
    assert sweep["memorySlicesAllocated"] == 8 and sweep["smSlicesAllocated"] == 7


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


def test_a_step_shows_a_photo_only_of_a_region_it_lights():
    """future_enhancements/03: a photo appears only on a beat that lights a
    region it illustrates, never on the first beat, and every photo the tour
    carries is local, used and mapped to real regions."""
    import pathlib

    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    tour = TOUR_RESPONSE.tour
    photos = {p.id: p for p in tour.photos}
    assert photos and set(photos) == set(PHOTO_REGIONS)
    region_ids = {r.id for r in ANATOMY.regions}
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= region_ids, pid
        assert photos[pid].url.startswith("/photos/"), pid
        assert (public / photos[pid].url.lstrip("/")).is_file(), pid
        assert photos[pid].caption.strip() and photos[pid].credit.strip(), pid
    assert tour.steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in tour.steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        lit = set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids)
        assert lit, f"{step.id} shows {step.photo_id} and lights none of its regions"
    assert shown == set(photos), "a photo no step shows"


def test_region_photos_are_the_tours_photos():
    """The anatomy page and the tour show the same file, caption and credit,
    and a region carries a photograph only if the photograph illustrates it."""
    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    by_url = {p.url: p for p in TOUR_RESPONSE.tour.photos}
    attached = [r for r in ANATOMY.regions if r.photo is not None]
    assert attached
    for r in attached:
        photo = by_url[r.photo.url]
        assert (r.photo.caption, r.photo.credit) == (photo.caption, photo.credit), r.id
        assert r.id in PHOTO_REGIONS[photo.id], r.id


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


def test_the_correct_choice_is_what_the_fault_step_delivers():
    """Unchanged neighbours: the correct choice says so, the pinned step's
    label says so, and its counters are 0 under MIG and 3 in the
    counterfactual."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert "unchanged" in correct.text
    step = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "unchanged" in step.label
    assert step.neighbours_disturbed == 0
    assert step.cf_neighbours_disturbed == 3
    assert "122, 140 and 28 units" in correct.text and "122, 140 and 28 units" in step.description


# --- DCI-049: the placement beat ----------------------------------------------


def test_the_placement_beat_follows_the_partition_and_moves_nothing():
    """The new beat sits straight after the ledger beat, on the same trace
    step, and lights only memory. The signature step is where it was."""
    ids = [s.id for s in TOUR.steps]
    assert ids.index("seven-free-and-still-no") == ids.index("the-ledger-closes") + 1
    step = STEPS["seven-free-and-still-no"]
    assert step.trace_cursor == STEPS["the-ledger-closes"].trace_cursor
    assert simulate()[step.trace_cursor].phase == "partition"
    assert {r.kind for r in ANATOMY.regions if r.id in step.region_ids} == {"memory"}
    assert step.duration_ms < STEPS[SIGNATURE_STEP_ID].duration_ms


def test_the_placement_beat_says_what_the_planner_computes():
    """Its numbers are the planner's, not authored twice."""
    from app.planner import first_fit, plan, stranded

    script = STEPS["seven-free-and-still-no"].script
    assert first_fit(["1g.10gb", "4g.40gb"]) == [("1g.10gb", 0), None]
    assert stranded([("1g.10gb", 0)])["free_memory_slices"] == 7
    assert plan(["1g.10gb", "4g.40gb"]) == [("1g.10gb", 6), ("4g.40gb", 0)]
    assert "Seven of eight memory slices are free" in script
    assert "position 6" in script and "position 0" in script
