"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is Dynamo-Triton's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import MAX_QUEUE_DELAY_US, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
TOP_LANE = {"queue", "batcher", "instance"}
BOTTOM_LANE = {"single-queue", "single-instance"}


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


def test_the_signature_step_pins_the_first_shared_batch():
    """The narration and the trace say the same thing at the same moment:
    three requests that arrived inside one delay window, on the GPU as one
    batch."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Three requests inside one delay window leave as one batch"
    assert state.batch_on_gpu == 3 and state.executing == 3
    assert state.max_batcher_hold_us == MAX_QUEUE_DELAY_US
    assert state.max_queue_delay_exceeded == 0 and state.requests_dropped == 0
    assert TOP_LANE | {"gpu"} <= set(step.region_ids)
    assert set(step.region_ids) <= set(state.active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    # The comparison lane is in frame, so the two can be read together.
    boxes = {r.id: r for r in ANATOMY.regions}
    for rid in TOP_LANE | BOTTOM_LANE:
        r = boxes[rid]
        assert _overlap(step.camera, r) == r.w * r.h, rid
    # The signature beat is the longest.
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_gets_a_beat():
    """The honest cost has its own beat: a lone request held, the instance
    idle, and the beat does not light the instance either."""
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["held-for-no-one"]
    assert longest == step.trace_cursor
    assert {"queue", "batcher"} <= set(step.region_ids)
    assert "instance" not in step.region_ids
    assert trace[longest].queued == 1 and trace[longest].executing == 0


def test_the_cost_beat_precedes_the_signature_beat():
    ids = [s.id for s in TOUR.steps]
    assert ids.index("held-for-no-one") < ids.index(SIGNATURE_STEP_ID)


def test_each_beat_lights_only_what_its_trace_step_lights():
    trace = simulate()
    for step in TOUR.steps:
        active = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= active, step.id


def test_the_backlog_beat_is_about_the_bottom_lane():
    trace = simulate()
    step = STEPS["one-at-a-time-falls-behind"]
    state = trace[step.trace_cursor]
    assert state.single_queued == 27 and state.served == 52
    assert BOTTOM_LANE <= set(step.region_ids)
    assert not TOP_LANE & set(step.region_ids)


def test_the_delay_beat_pins_a_wait_longer_than_the_delay():
    trace = simulate()
    state = trace[STEPS["delay-bounds-the-hold"].trace_cursor]
    assert state.phase == "burst"
    assert state.max_queue_wait_us > MAX_QUEUE_DELAY_US
    assert state.max_batcher_hold_us <= MAX_QUEUE_DELAY_US
    assert state.max_queue_delay_exceeded == 0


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
    assert base["tour"]["steps"][0]["id"] == "one-model-two-lanes"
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
    body = client.get("/api/batch?level=5").json()
    last = body["trace"][-1]
    assert last["requestsDropped"] == 0 and last["maxQueueDelayExceeded"] == 0
    assert last["arrived"] == last["served"] == last["singleServed"] == 68
    assert last["gpuBusyUs"] == 72_000 and last["singleGpuBusyUs"] == 170_000
    assert body["settings"]["maxBatchSize"] == 8
    assert body["settings"]["maxQueueDelayUs"] == 2_000
    assert len(body["batches"]) == 19
    assert [row["id"] for row in body["comparison"]] == ["single", "no-delay", "dynamic"]
    assert "max_queue_delay_microseconds: 2000" in body["configText"]
    assert body["introTitle"].strip() and body["intro"].strip()
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path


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


def test_the_answer_is_the_batch_of_three_the_signature_step_shows():
    """The correct choice is three requests as one batch, which is the pinned
    trace step's own label, and the explanation quotes its timings."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("Three requests as one batch")
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "Three requests inside one delay window leave as one batch"
    assert "all three leave as one batch" in state.description
    assert "all three leave as one batch" in q.explanation
    assert "One execution of 3.5 ms" in state.description and "One execution of 3.5 ms" in q.explanation


def test_the_generate_beat_quotes_the_generate_runs():
    """DCI-119: the beat's figures are app/generate.py's seeded runs."""
    from app.generate import INFLIGHT, V1, generate_response

    step = next(s for s in TOUR.steps if s.id == "writes-without-waiting")
    r = generate_response()
    sat = {(x.triton_max_batch_size, x.batching_strategy): x for x in r.saturated}
    loop = {(x.triton_max_batch_size, x.load, x.batching_strategy): x for x in r.open_loop}
    assert f"{round(100 * sat[(8, V1)].occupancy)}%" in step.script
    ratio = sat[(8, INFLIGHT)].tokens_per_s / sat[(8, V1)].tokens_per_s
    assert f"{ratio:.2f} times" in step.script
    assert f"{loop[(8, 0.85, V1)].mean_short_s:.2f} s" in step.script
    assert f"{loop[(8, 0.85, INFLIGHT)].mean_short_s:.2f} s" in step.script
