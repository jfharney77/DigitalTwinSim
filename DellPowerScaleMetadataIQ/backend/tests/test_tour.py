"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is MetadataIQ's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import GHOST, query_reach, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}
CLUSTER_KINDS = {"namespace", "snapshot", "changelist", "transfer"}
CLUSTER_REGIONS = {rid for rid, k in KIND.items() if k in CLUSTER_KINDS}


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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal > steps[0].layer_reveal


def test_the_signature_step_pins_the_question():
    """The narration and the trace say the same thing at the same moment:
    the question is asked of the index, and no cluster is involved."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "A question is asked of the index, and no cluster hears it"
    assert state.phase == "query"
    assert state.directories_walked_by_query == 0
    assert state.tree_walk_avoided_dirs_k == 60_000
    assert set(step.region_ids) == set(state.active_regions) == query_reach() | {"client"}
    assert not CLUSTER_REGIONS & set(step.region_ids)
    assert "wan" not in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    # The signature shows the whole map, so the dark clusters are on screen.
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_tour_never_lights_the_tree_walk():
    """The ghost is on screen and never spotlit, in the tour as in the
    trace; and it is on the deepest layer, so the peel never fades it."""
    for step in TOUR.steps:
        assert GHOST not in step.region_ids, step.id
    layers = layer_map(ANATOMY)
    assert layers[GHOST] == max(layers.values())


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["first-build-ships-everything"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "baseline"
    assert {"wan", "index"} <= set(step.region_ids)


def test_the_staleness_beat_precedes_the_question():
    """The tour shows the index ageing before it shows the index answering,
    so the answer is never mistaken for a live view."""
    trace = simulate()
    ids = [s.id for s in TOUR.steps]
    drift = STEPS["index-ages-between-cycles"]
    assert trace[drift.trace_cursor].phase == "drift"
    assert ids.index("index-ages-between-cycles") < ids.index(SIGNATURE_STEP_ID)
    assert ids.index(SIGNATURE_STEP_ID) < ids.index("answer-as-of-a-snapshot")
    assert trace[STEPS["answer-as-of-a-snapshot"].trace_cursor].phase == "answer"


def test_each_beat_lights_only_what_its_trace_step_lights():
    trace = simulate()
    for step in TOUR.steps:
        active = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= active, step.id


def test_clusters_are_lit_as_a_set():
    for kind in CLUSTER_KINDS:
        ids = {rid for rid, k in KIND.items() if k == kind}
        for step in TOUR.steps:
            lit = ids & set(step.region_ids)
            assert not lit or lit == ids, (step.id, kind)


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
    assert base["tour"]["steps"][0]["id"] == "three-clusters-no-index"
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


def test_the_tour_says_the_numbers_are_illustrative():
    client = TestClient(api)
    for level in (1, 3):
        body = client.get(f"/api/tour?level={level}").json()
        last = body["tour"]["steps"][-1]["script"]
        assert "illustrative" in last or "made-up" in last, level


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/index?level=5").json()
    assert len(body["trace"]) == 11
    assert all(s["directoriesWalkedByQuery"] == 0 for s in body["trace"])
    assert body["trace"][0]["indexAgeMinutes"] is None
    assert body["trace"][-1]["indexAgeMinutes"] == 4
    assert body["trace"][-1]["treeWalkAvoidedDirsK"] == 60_000
    assert [row["name"] for row in body["clusters"]] == ["ams-prod", "aus-media", "sgp-archive"]
    assert "mtime" in body["question"] and body["schedule"].startswith("every day")
    assert body["introTitle"].strip() and body["intro"].strip()
    assert body != client.get("/api/index?level=1").json()
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path


def test_a_step_shows_a_photo_only_of_something_it_lights():
    """A photo appears on a beat that lights the part it shows, never on the
    opening beat, and every photo the tour carries is shown somewhere."""
    from app.tour import PHOTO_REGIONS

    known = set(TOUR_RESPONSE.layers)  # the layer map covers the whole map
    photos = {p.id for p in TOUR_RESPONSE.tour.photos}
    assert photos and set(PHOTO_REGIONS) == photos
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= known, pid
    steps = TOUR_RESPONSE.tour.steps
    assert steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        assert set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids), (
            f"{step.id} shows {step.photo_id!r} but lights none of "
            f"{PHOTO_REGIONS[step.photo_id]}"
        )
    assert shown == photos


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


def test_the_correct_choice_is_the_zero_the_query_step_computes():
    """No directory is walked: the correct choice says none, and the pinned
    step's counter is the engine's zero with no cluster region lit."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert correct.text.startswith("None") and "index" in correct.text
    step = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert step.directories_walked_by_query == 0
    assert set(step.active_regions) <= {"client", "kibana", "index"}
    assert "60 million" in q.explanation and "60 million" in step.description
