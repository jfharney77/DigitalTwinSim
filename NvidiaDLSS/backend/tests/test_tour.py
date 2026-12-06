"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is DLSS's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import PANEL_PIXELS_PER_SECOND, simulate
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


def test_the_signature_id_is_the_one_the_course_links_to():
    assert SIGNATURE_STEP_ID == "one-pixel-in-sixteen"


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_step_where_the_share_becomes_one_sixteenth():
    """Narration and trace agree at the same moment: the ledger gains its
    third column, and one displayed pixel in sixteen is rendered. At NVIDIA's
    model costs that is 236 frames, four short of the panel, and the share
    is 1/16 all the same."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "generate"
    assert trace[i].label == "Three frames generated for each one rendered — 1 pixel in 16"
    assert (trace[i].rendered_share_num, trace[i].rendered_share_den) == (1, 16)
    assert (trace[i - 1].rendered_share_num, trace[i - 1].rendered_share_den) == (1, 4)
    assert trace[i].displayed_pixels == 1_957_478_400
    assert trace[i].displayed_pixels + trace[i].pixels_short_of_panel == PANEL_PIXELS_PER_SECOND
    assert trace[i].rendered_pixels * 16 == trace[i].displayed_pixels
    assert "236" in STEPS[SIGNATURE_STEP_ID].script and "3.32 ms" in STEPS[SIGNATURE_STEP_ID].script
    assert trace[i].pixels_unaccounted == 0
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "1,957,478,400" in script and "122,342,400" in script
    assert "15 of every 16" in script and "NVIDIA" in script


def test_the_signature_step_lights_the_whole_ledger_strip():
    step = STEPS[SIGNATURE_STEP_ID]
    kinds = [BOXES[r].kind for r in step.region_ids]
    assert kinds.count("rendered") == 1
    assert kinds.count("upscaled") == 3
    assert kinds.count("generated") == 3


def test_the_tour_argues_in_the_twins_order():
    """Render, upscale, generate; then the two costs; then 6X."""
    ids = list(STEPS)
    order = ["render-a-quarter", "upscale-from-history", SIGNATURE_STEP_ID,
             "input-follows-the-rendered-rate", "what-the-models-cost", "sixth-gear"]
    assert [i for i in ids if i in order] == order
    trace = simulate()
    phases = {sid: trace[STEPS[sid].trace_cursor].phase for sid in ids}
    assert phases == {
        "a-second-of-4k": "native",
        "render-a-quarter": "render",
        "upscale-from-history": "upscale",
        SIGNATURE_STEP_ID: "generate",
        "one-frame-per-slot": "pace",
        "input-follows-the-rendered-rate": "latency",
        "what-the-models-cost": "cost",
        "sixth-gear": "shift",
    }


def test_the_latency_beat_is_pinned_to_the_longest_stage_and_lights_the_sample():
    trace = simulate()
    step = STEPS["input-follows-the-rendered-rate"]
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert step.trace_cursor == longest
    assert "sample-tick" in step.region_ids
    s = trace[step.trace_cursor]
    assert s.input_sample_hz == 59 and s.displayed_hz == 236 and s.hold_back_ms == 12.712
    assert "12.712" in step.script and "twin's arithmetic" in step.script


def test_the_last_beat_is_pinned_to_one_in_twenty_four():
    s = simulate()[STEPS["sixth-gear"].trace_cursor]
    assert (s.rendered_share_num, s.rendered_share_den) == (1, 24)
    assert "1/24" in STEPS["sixth-gear"].script


def test_lit_regions_are_lit_in_the_trace_at_that_moment():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_lit_regions_are_never_ghosted_by_the_peel():
    layers = layer_map(ANATOMY)
    for step in TOUR.steps[1:-1]:
        for rid in step.region_ids:
            assert layers[rid] >= step.layer_reveal, (step.id, rid)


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
    assert base["tour"]["steps"][0]["id"] == "a-second-of-4k"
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


def test_vendor_figures_are_always_attributed():
    """Any beat, at any level, that quotes 15 of 16, 35% or five times says
    whose figure it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            for needle in ("15 of every 16", "15 of 16", "35%", "five times"):
                if needle in text:
                    assert "NVIDIA" in text, (level, s["id"], needle)


def test_pixels_endpoint_serves_the_hero_counter_and_the_ledgers():
    client = TestClient(api)
    body = client.get("/api/pixels?level=1").json()
    state = body["trace"][3]
    for key in ("renderWidthPx", "renderHeightPx", "outputWidthPx", "outputHeightPx",
                "frameMultiplier", "upscaling", "generating", "paced", "onPanel",
                "renderedFrames", "generatedFrames", "framesOut", "displaySlots",
                "slotsPerFrame", "renderedPixels", "upscaledPixels", "generatedPixels",
                "displayedPixels", "pixelsUnaccounted", "panelPixelsPerSecond",
                "pixelsShortOfPanel", "renderedShareNum", "renderedShareDen",
                "renderedPixelShare", "inputSampleHz", "displayedHz", "inputIntervalMs",
                "displayIntervalMs", "holdBackIntervals", "holdBackMs",
                "cfInputIntervalMs", "renderUs", "upscaleUs", "generateUs", "unspentUs",
                "modelVramMb", "cfNativeFps", "frameRateMultiple", "pixelMultiple",
                "elapsedMs", "cycleCost", "activeRegions"):
        assert key in state, key
    assert state["renderedPixelShare"] == 1 / 16
    assert state["pixelsUnaccounted"] == 0
    assert state["displayedPixels"] == 1_957_478_400
    assert state["displayedPixels"] + state["pixelsShortOfPanel"] == 1_990_656_000
    assert body["panelPixelsPerSecond"] == 1_990_656_000 and body["panelHz"] == 240
    assert body["outputFramePixels"] == 8_294_400
    assert [r["id"] for r in body["modes"]][4] == "performance-4x"
    for key in ("renderWidthPx", "frameMultiplier", "shareNum", "shareDen",
                "inputSampleHz", "holdBackMs", "displayedPixels"):
        assert key in body["modes"][0], key
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/pixels?level=9").status_code == 422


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


def test_the_correct_choice_is_the_share_the_generation_step_computes():
    """One in sixteen, from a ledger that closes: the correct choice quotes
    the fraction the pinned step computes, and the step before it is 1/4."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert correct.text.startswith("1/16")
    trace = simulate()
    step = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    before = trace[STEPS[_asking().id].trace_cursor]
    assert (step.rendered_share_num, step.rendered_share_den) == (1, 16)
    assert (before.rendered_share_num, before.rendered_share_den) == (1, 4)
    assert step.rendered_pixels * 16 == step.displayed_pixels == 1_957_478_400
    assert step.displayed_pixels + step.pixels_short_of_panel == PANEL_PIXELS_PER_SECOND
    assert "1,957,478,400" in q.explanation
    assert step.pixels_unaccounted == 0
