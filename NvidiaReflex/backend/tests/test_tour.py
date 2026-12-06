"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is this twin's."""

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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_empty_queue():
    """Narration and trace agree at the same moment: the frame is handed to
    the GPU with 0 ms in the render queue, where the counterfactual waits 16
    (6 blocked, 10 queued)."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "queue"
    assert trace[i].label == "The hand-off — no queue to wait in"
    assert trace[i].ms_waiting_in_render_queue == 0
    assert trace[i].ms_blocked_by_back_pressure == 0
    assert trace[i].cf_ms_waiting_in_render_queue == 10.0
    assert trace[i].cf_ms_blocked_by_back_pressure == 6.0
    assert trace[i].cf_click_age_ms - trace[i].click_age_ms == 16.0
    assert trace[i - 1].cf_click_age_ms == trace[i - 1].click_age_ms


def test_the_signature_step_frames_the_pacer_the_queue_and_the_gpu():
    """The cause (the pacer, upstream) and the effect (the empty queue in
    front of the GPU) are in one frame."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ["frame-pacer", "driver", "render-queue", "gpu"]:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(step.region_ids) == {"frame-pacer", "driver", "render-queue", "gpu"}


def test_the_tour_follows_the_click_in_order():
    """One beat per stretch of the path, cursors strictly forward until the
    closing recap."""
    cursors = [s.trace_cursor for s in TOUR.steps]
    assert cursors == [0, 2, 5, 6, 7, 9, 10, 10]


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["ten-milliseconds-remain"].trace_cursor
    assert STEPS["ten-milliseconds-remain"].region_ids == ["gpu"]


def test_the_frame_warp_beat_is_pinned_to_the_epilogue_and_says_its_status():
    trace = simulate()
    beat = STEPS["frame-warp-announced"]
    assert trace[beat.trace_cursor].phase == "warp"
    assert "frame-warp" in beat.region_ids
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        script = next(s["script"] for s in body["tour"]["steps"] if s["id"] == beat.id)
        assert "2026" in script, level
        assert "November" in script, level
        assert "NVIDIA" in script, level


def test_frame_warp_is_lit_only_on_the_frame_warp_beat():
    for step in TOUR.steps:
        if step.id != "frame-warp-announced":
            assert "frame-warp" not in step.region_ids, step.id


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
    assert base["tour"]["steps"][0]["id"] == "one-click-to-photons"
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


def test_percentage_claims_are_always_nvidias():
    """Any beat, at any level, that quotes a percentage says whose it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "%" in s["script"] or "percent" in s["script"]:
                assert "NVIDIA" in s["script"], (level, s["id"])


def test_click_endpoint_serves_the_hero_counter_and_both_ledgers():
    client = TestClient(api)
    body = client.get("/api/click?level=1").json()
    state = body["trace"][6]
    for key in ("stageMs", "cfStageMs", "clickAgeMs", "cfClickAgeMs",
                "stageStartMs", "stageEndMs", "cfStageStartMs", "cfStageEndMs",
                "overlapMs", "cfOverlapMs", "stageSumMs", "cfStageSumMs",
                "msWaitingInRenderQueue", "cfMsWaitingInRenderQueue",
                "msBlockedByBackPressure", "cfMsBlockedByBackPressure",
                "pacerSleepMs", "framesPerSecond", "cfFramesPerSecond",
                "frameWarpShipping", "aimAgeMsWithFrameWarp", "cycleCost",
                "activeRegions"):
        assert key in state, key
    assert state["msWaitingInRenderQueue"] == 0
    assert state["cfMsWaitingInRenderQueue"] == 10.0
    assert body["endToEndMs"] == 23.5 and body["cfEndToEndMs"] == 40.0
    assert body["stageSumMs"] == 25.0 and body["cfStageSumMs"] == 41.0
    assert body["savedMs"] == 16.5
    assert [m["id"] for m in body["modes"]] == [
        "gpu-off", "gpu-driver-ultra", "gpu-reflex", "cpu-off", "cpu-reflex",
    ]
    assert body["modes"][-1]["savedMs"] == 0
    assert body["trace"][-1]["aimAgeMsWithFrameWarp"] == 6.0
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/click?level=9").status_code == 422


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


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice says 0 ms in the queue; the two wrong ones are the
    counterfactual's two waits. All three are the trace's own numbers."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    s = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert right.text.startswith("0 ms") and s.ms_waiting_in_render_queue == 0
    wrong = sorted(c.text.split(":")[0] for c in q.choices if not c.correct)
    assert wrong == sorted([
        f"{s.cf_ms_waiting_in_render_queue:g} ms",
        f"{s.cf_ms_blocked_by_back_pressure:g} ms",
    ])
    assert "0 ms in the render queue" in q.explanation
    assert "0 ms in the render queue" in STEPS[SIGNATURE_STEP_ID].script
