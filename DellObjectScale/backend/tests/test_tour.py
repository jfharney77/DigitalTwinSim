"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is ObjectScale's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY, NODE_IDS
from app.engine import GHOST, KEY, partition_of, simulate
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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal > steps[0].layer_reveal
    total = sum(s.duration_ms for s in steps)
    assert 2 * 60_000 <= total <= 6 * 60_000


def test_the_signature_step_is_named_as_briefed():
    assert SIGNATURE_STEP_ID == "gave-up-the-tree"
    assert SIGNATURE_STEP_ID in STEPS


def test_the_signature_step_pins_the_hash():
    """The narration and the trace say the same thing at the same moment:
    the whole key is hashed once, and no directory is opened."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "The whole key is hashed once: partition 76 of 128, and no directory is opened"
    assert state.phase == "shard"
    assert state.namespace_depth == 1 and state.directories == 0
    assert state.lookups_per_key == 1 and state.tree_lookups_per_key == 5
    assert state.partition == partition_of(KEY) == 76
    assert set(step.region_ids) == set(state.active_regions) == {"router", "namespace"}
    assert GHOST not in step.region_ids
    # The signature shows the whole map, so the dark tree is on screen.
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)
    assert "76" in step.script and "five" in step.script


def test_the_tour_never_lights_the_tree():
    """The ghost is on screen and never spotlit, in the tour as in the
    trace; and it is on the deepest layer, so the peel never fades it."""
    for step in TOUR.steps:
        assert GHOST not in step.region_ids, step.id
    layers = layer_map(ANATOMY)
    assert layers[GHOST] == max(layers.values())
    assert set(layers) == set(KIND)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["listing-is-the-price"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "list"
    assert "namespace" in step.region_ids and "search" not in step.region_ids


def test_the_cost_is_shown_before_the_remedy():
    """The tour shows the listing before the search, so the search is never
    mistaken for something the flat namespace gave for free."""
    trace = simulate()
    ids = [s.id for s in TOUR.steps]
    assert ids.index(SIGNATURE_STEP_ID) < ids.index("listing-is-the-price")
    assert ids.index("listing-is-the-price") < ids.index("search-follows-the-answer")
    found = STEPS["search-follows-the-answer"]
    assert trace[found.trace_cursor].phase == "search"
    assert "namespace" not in found.region_ids and "search" in found.region_ids


def test_the_rebalance_beat_lights_every_node():
    trace = simulate()
    step = STEPS["data-moves-keys-do-not"]
    assert trace[step.trace_cursor].phase == "rebalance"
    assert trace[step.trace_cursor].keys_changed == 0
    assert set(NODE_IDS) <= set(step.region_ids)


def test_each_beat_lights_only_what_its_trace_step_lights():
    trace = simulate()
    for step in TOUR.steps:
        active = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= active, step.id


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id
    intro = reg.get(TOUR.intro)
    assert intro is not None and {1, 3, 5} <= set(intro)


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-bucket-of-keys"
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
    body = client.get("/api/object?level=5").json()
    assert len(body["trace"]) == 11
    assert all(s["namespaceDepth"] == 1 for s in body["trace"])
    assert all(s["directories"] == 0 for s in body["trace"])
    assert body["trace"][0]["partition"] is None
    assert body["trace"][-1]["partition"] == 76
    assert body["trace"][7]["listRequests"] == 120_001
    assert body["trace"][8]["searchRequests"] == 42
    assert body["key"] == KEY and len(body["keys"]) == 6
    assert "pedestrian" in body["question"]
    assert body["introTitle"].strip() and body["intro"].strip()
    assert body != client.get("/api/object?level=1").json()
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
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
    """One hash of the whole key, at every level, as the signature script and its trace step say."""
    phrase = "hashed once"
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    assert phrase in f"{state.label} {state.description}"
    assert phrase in right.text
    assert phrase in q.explanation
    for wrong in (c for c in q.choices if not c.correct):
        assert phrase not in wrong.text
