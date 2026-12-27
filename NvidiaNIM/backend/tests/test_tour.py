"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the NIM container's."""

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


def test_the_signature_step_id_is_the_assigned_one():
    assert SIGNATURE_STEP_ID == "profile-chosen-at-startup"


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_selection():
    """Narration and trace agree at the same moment: the GPU has been seen,
    and only now is a profile chosen."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == "Select — the profile is chosen after the GPU is seen"
    assert trace[i].phase == "select"
    assert trace[i].selected_profile == "vllm-fp8-tp1-pp1"
    assert trace[i - 1].selected_profile == "" and trace[i - 1].gpu_count == 1
    assert trace[i].application_code_changes == 0
    assert trace[i].bytes_downloaded_on_restart == 0
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "after it sees the GPU" in script
    assert "84 GB" in script and "54 GB" in script


def test_the_signature_step_frames_the_selector_between_manifest_and_gpus():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("manifest", "selector", "gpu"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(step.region_ids) == {"manifest", "selector", "gpu"}
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_registry_is_lit_on_exactly_one_beat():
    lit = [s.id for s in TOUR.steps if "registry" in s.region_ids]
    assert lit == ["the-one-long-download"]
    assert "registry" not in STEPS["restart-from-the-cache"].region_ids


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["the-one-long-download"]
    assert longest == step.trace_cursor
    assert "cache" in step.region_ids


def test_both_hero_counters_get_a_beat_at_the_step_that_proves_them():
    trace = simulate()
    restart = trace[STEPS["restart-from-the-cache"].trace_cursor]
    assert restart.phase == "restart" and restart.downloaded_this_start_gb == 0
    same = trace[STEPS["same-request-different-gpus"].trace_cursor]
    assert same.phase == "unchanged" and same.application_code_changes == 0
    assert same.selected_profile != trace[STEPS[SIGNATURE_STEP_ID].trace_cursor].selected_profile


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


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
    assert base["tour"]["steps"][0]["id"] == "one-image-no-weights"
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


def test_the_selection_rule_is_attributed():
    """At the standard level the signature beat says what NVIDIA documents
    and what is this twin's reading."""
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "NVIDIA documents" in script
    assert "twin's reading" in script
    assert "illustrative" in script


def test_startup_endpoint_serves_the_hero_counters_and_the_ledger():
    client = TestClient(api)
    body = client.get("/api/startup?level=1").json()
    chosen = body["trace"][STEPS[SIGNATURE_STEP_ID].trace_cursor]
    for key in ("applicationCodeChanges", "bytesDownloadedOnRestart", "host",
                "gpuCount", "gpuMemoryGbEach", "containerStarts", "profiles",
                "profilesInManifest", "profilesCompatible", "selectedProfile",
                "profileFilesGb", "downloadedThisStartGb", "servedFromCacheGb",
                "cacheGb", "downloadedTotalGb", "weightsInGpuMemoryGb",
                "proxyUp", "backendUp", "live", "ready", "requestsServed",
                "requestPath", "requestModel", "secondsToReady", "clockSeconds",
                "cycleCost", "activeRegions"):
        assert key in chosen, key
    assert chosen["selectedProfile"] == "vllm-fp8-tp1-pp1"
    for key in ("description", "precision", "tensorParallel", "weightsGb",
                "estimatedGbPerGpu", "fit", "selected"):
        assert key in chosen["profiles"][0], key
    assert all(s["applicationCodeChanges"] == 0 for s in body["trace"])
    assert all(s["bytesDownloadedOnRestart"] == 0 for s in body["trace"])
    book = body["ledger"]
    for key in ("starts", "requestOnFirstHost", "requestOnSecondHost",
                "fieldsCompared", "applicationCodeChanges", "profilesChosen",
                "bytesDownloadedOnRestart", "bytesDownloadedOnRestartWithoutVolume"):
        assert key in book, key
    assert book["bytesDownloadedOnRestartWithoutVolume"] == 30_000_000_000
    for key in ("host", "gpus", "selectedProfile", "profileFilesGb",
                "downloadedGb", "servedFromCacheGb", "secondsToReady"):
        assert key in book["starts"][0], key
    assert body["introTitle"] and body["intro"]
    assert client.get("/api/health").status_code == 200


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


# --- the question before the signature beat (spec 29) -------------------------

#: The second question, about a fleet, sits on the download beat (DCI-264).
FLEET_STEP_ID = "the-one-long-download"


def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert [s.id for s in asking][1:] == [FLEET_STEP_ID]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    """So the signature beat is the answer the reader just committed to."""
    ids = [s.id for s in TOUR.steps]
    assert ids.index(_asking().id) == ids.index(SIGNATURE_STEP_ID) - 1


def test_the_question_is_authored_at_one_three_and_five():
    reg = registry()
    questions = [s.question for s in TOUR.steps if s.question is not None]
    for text in [
        t for q in questions for t in (q.prompt, q.explanation, *(c.text for c in q.choices))
    ]:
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
        assert [s["id"] for s in asking] == [step_id, FLEET_STEP_ID]
        q = asking[0]["question"]
        assert [c["correct"] for c in q["choices"]] == [c.correct for c in _asking().question.choices]
        assert q["prompt"].strip() and q["explanation"].strip()
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice says, at every level, what the trace step pinned by
    the signature beat says; no wrong choice does."""
    from app.engine import simulate as _simulate

    reg = registry()
    q = _asking().question
    keywords = ['when the container starts', 'at startup']
    right = next(c for c in q.choices if c.correct)
    for text in reg[right.text].values():
        assert any(k in text.lower() for k in keywords), text
    for wrong in (c for c in q.choices if not c.correct):
        for text in reg[wrong.text].values():
            assert not any(k in text.lower() for k in keywords), text
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    pinned = _simulate()[signature.trace_cursor]
    assert "after it sees the GPU" in pinned.description


def test_the_fleet_question_quotes_the_fleet_model():
    from app.fleet import FleetInputs, direct, shared_cache

    q = next(s for s in TOUR.steps if s.id == FLEET_STEP_ID).question
    inputs = FleetInputs(16)
    for text in registry()[q.explanation].values():
        assert f"{direct(inputs).download_s:.0f} s" in text
        assert f"{shared_cache(inputs).download_s:.0f} s" in text.replace("\n", " ")
