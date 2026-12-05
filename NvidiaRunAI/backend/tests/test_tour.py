"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is NVIDIA Run:ai's."""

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
KIND = {r.id: r.kind for r in ANATOMY.regions}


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


def test_the_signature_id_is_the_one_the_course_links_to():
    assert SIGNATURE_STEP_ID == "borrowed-then-returned"


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_borrowed_gpus_going_back():
    """The narration and the trace say the same thing at the same moment:
    the owner asked inside its quota, the borrower was evicted, and the
    owner's workload is running on the GPUs that were on loan."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Reclaimed: the borrowed GPUs go back to their owner"
    assert state.phase == "reclaim"
    assert state.guarantees_violated == 0 and state.gpus_idle_while_jobs_wait == 0
    before = trace[step.trace_cursor - 1]
    lent = {g.index for g in before.gpus if g.job_id == "v-sweep" and g.over_quota}
    assert len(lent) == 8
    assert {g.index for g in state.gpus if g.job_id == "n-finetune"} == lent
    assert not any(g.over_quota for g in state.gpus if g.job_id == "n-finetune")
    assert state.owner_wait_minutes == 1 and state.evictions == 1
    # The other policy would still have the owner waiting here.
    assert next(c for c in state.counterfactuals if c.policy == "noreclaim").guarantees_violated == 1
    assert set(step.region_ids) == set(state.active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_frames_everything_it_lights():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in STEPS[SIGNATURE_STEP_ID].region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_loan_comes_before_the_return_and_the_cost_after():
    trace = simulate()
    order = list(STEPS)
    i = order.index(SIGNATURE_STEP_ID)
    assert order[i - 2] == "ten-on-loan"
    assert trace[STEPS["ten-on-loan"].trace_cursor].gpus_borrowed == 10
    assert order[i - 1] == "the-owner-returns"
    assert trace[STEPS["the-owner-returns"].trace_cursor].phase == "return"
    cost = STEPS[order[i + 1]]
    assert cost.id == "lost-since-the-checkpoint"
    assert "checkpoint-store" in cost.region_ids
    assert "200" in cost.script
    assert trace[cost.trace_cursor].lost_gpu_minutes == 200


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["lost-since-the-checkpoint"].trace_cursor
    assert trace[longest].phase == "reclaim"


def test_beats_on_a_scheduling_step_light_what_the_trace_lights():
    """Apart from the opening beats and the close-up on the cost, a beat
    lights exactly the regions the engine marks active at its step."""
    trace = simulate()
    free = {"one-pool-three-projects", "declared-not-placed", "lost-since-the-checkpoint"}
    for step in TOUR.steps:
        state = trace[step.trace_cursor]
        if step.id in free:
            continue
        assert set(step.region_ids) == set(state.active_regions), step.id
    close_up = STEPS["lost-since-the-checkpoint"]
    assert set(close_up.region_ids) <= set(trace[close_up.trace_cursor].active_regions)


def test_storage_is_lit_only_where_a_checkpoint_matters():
    trace = simulate()
    for step in TOUR.steps:
        if "checkpoint-store" in step.region_ids:
            assert trace[step.trace_cursor].phase in ("return", "reclaim", "resume"), step.id


def test_the_counterfactuals_are_named_in_the_narration():
    assert "static" in STEPS["ten-on-loan"].script.lower()
    assert "230" in STEPS["the-owner-returns"].script
    last = STEPS["the-days-ledger"].script
    for figure in ("20,312", "17,440", "20,520"):
        assert figure in last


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
    assert base["tour"]["steps"][0]["id"] == "one-pool-three-projects"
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


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/schedule?level=5").json()
    last = body["trace"][-1]
    assert last["gpusIdleWhileJobsWait"] == 0 and last["guaranteesViolated"] == 0
    assert last["lostGpuMinutes"] == 200 and last["usefulGpuMinutes"] == 20312
    assert {"nodeRegion", "jobId", "overQuota"} <= set(last["gpus"][0])
    assert {"progressMinutes", "checkpointedMinutes", "lostGpuMinutes"} <= set(last["jobs"][0])
    assert {"withinQuota", "overQuota", "unusedQuota", "queueRegion"} <= set(last["projects"][0])
    assert {"gpusIdleWhileJobsWait", "guaranteesViolated", "ownerWaitMinutes"} <= set(
        last["counterfactuals"][0]
    )
    assert body["pool"]["poolGpus"] == 32 and len(body["pool"]["jobs"]) == 8
    assert body["introTitle"]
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
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice, the explanation and the trace step the signature
    beat pins all carry the same claim, in the same words."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "back to pending" in right.text
    assert "lostGpuMinutes" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "goes back to pending in its project's queue" in state.description
    for wrong in (c for c in q.choices if not c.correct):
        assert "back to pending" not in wrong.text
