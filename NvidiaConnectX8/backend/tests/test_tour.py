"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the ConnectX-8's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY, RDMA_PATH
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


def test_signature_step_id():
    assert SIGNATURE_STEP_ID == "kernel-leaves-the-data-path"


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_transfer_step():
    """The narration and the trace make the same claim at the same moment:
    payload is moving, the hero counters are zero, the socket path's are
    not, and the kernel has made no call since the connection."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "transfer"
    assert state.label == "Transfer — GPU memory to GPU memory, the kernel dark"
    assert state.link_gbps > 0 and state.payload_delivered_gb > 0
    assert state.host_memory_copies == 0 and state.kernel_crossings_per_message == 0
    assert (state.cf_host_memory_copies, state.cf_kernel_crossings_per_message) == (4, 2)
    assert state.control_path_kernel_calls == trace[i - 1].control_path_kernel_calls
    assert trace[i - 1].payload_delivered_gb == 0
    assert not {KIND[r] for r in state.active_regions} & {"control", "kernelstack", "hostmemory"}


def test_the_signature_step_lights_the_rdma_path_and_peels_the_kernel():
    step = STEPS[SIGNATURE_STEP_ID]
    assert step.region_ids == RDMA_PATH.region_ids
    lit = {KIND[r] for r in step.region_ids}
    assert not lit & {"control", "kernelstack", "hostmemory", "application"}
    layers = layer_map(ANATOMY)
    assert step.layer_reveal == max(layers.values())
    # Everything in the kernel row is on a shallower layer, so it is peeled.
    for r in ANATOMY.regions:
        if r.kind in {"control", "kernelstack", "hostmemory"}:
            assert layers[r.id] < step.layer_reveal, r.id
    # The camera still frames the kernel row, so its absence is visible.
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in [*step.region_ids, "host-ram-a", "tcp-stack-b", "rdma-control-a"]:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_counterfactual_beat_lights_what_the_trace_never_does():
    """The ordinary-route beat is the only one that lights host RAM and the
    TCP/IP stack, and it comes before any trace step that moves data."""
    for step in TOUR.steps:
        kinds = {KIND[r] for r in step.region_ids}
        if step.id == "the-ordinary-route":
            assert {"hostmemory", "kernelstack"} <= kinds
            assert step.trace_cursor == 0
        else:
            assert not kinds & {"hostmemory", "kernelstack"}, step.id


def test_registration_and_the_longest_stage_each_get_a_beat():
    trace = simulate()
    step = STEPS["pinning-is-the-price"]
    assert trace[step.trace_cursor].phase == "register"
    assert "gpu-mem-a" in step.region_ids and "rdma-control-a" in step.region_ids
    # Since the 2026-12-05 rebuild the longest stage is the reuse step.
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert STEPS["paid-once-used-again"].trace_cursor == longest
    assert trace[longest].phase == "reuse"


def test_the_pinning_beat_says_whose_figure_it_is():
    from app.leveling import leveled

    for level in (1, 3, 5):
        text = leveled(STEPS["pinning-is-the-price"], level).script
        assert "8 m" in text and "illiseconds" in text, level
        assert "second and a half" not in text and "1.5" not in text, level


def test_the_reuse_beat_is_the_reuse_step():
    trace = simulate()
    assert trace[STEPS["paid-once-used-again"].trace_cursor].phase == "reuse"
    assert trace[STEPS["kernel-at-the-edges"].trace_cursor].phase == "teardown"


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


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


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-servers-one-tensor"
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


def test_transfer_endpoint_serves_the_trace_and_the_arithmetic():
    client = TestClient(api)
    body = client.get("/api/transfer?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["hostMemoryCopies"] == 0 for s in body["trace"])
    assert all(s["kernelCrossingsPerMessage"] == 0 for s in body["trace"])
    assert body["arithmetic"]["socketHostMemoryCopies"] == 4
    anatomy = client.get("/api/anatomy").json()
    assert [p["id"] for p in anatomy["paths"]] == ["rdma", "socket"]


def test_vendor_claims_are_labelled_as_nvidias():
    """Any served text quoting NVIDIA's 10X or 1.6x figure says whose it is."""
    client = TestClient(api)
    import json

    for path in ("/api/catalog", "/api/anatomy", "/api/usecases", "/api/tour"):
        text = json.dumps(client.get(path).json())
        for needle in ("10X", "1.6x"):
            at = text.find(needle)
            while at != -1:
                window = text[max(0, at - 300): at + 300]
                assert "NVIDIA" in window, (path, needle)
                at = text.find(needle, at + 1)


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


def test_the_answer_is_the_zero_the_signature_step_computes():
    """The correct choice is zero kernel crossings per message, the counter
    the pinned trace step computes from the drawn path, beside the socket
    path's two."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.kernel_crossings_per_message == 0 and state.host_memory_copies == 0
    assert (state.cf_host_memory_copies, state.cf_kernel_crossings_per_message) == (4, 2)
    assert state.control_path_kernel_calls == 16
    assert right.text.startswith("Zero") and "own address space" in right.text
    for text in registry()[q.explanation].values():
        assert "zero" in text and "four and two" in text
