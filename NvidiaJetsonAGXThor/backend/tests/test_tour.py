"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Jetson AGX Thor's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import PERIOD_US, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import LOOP_PATH, SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}
OFF_ROBOT = {r.id for r in ANATOMY.regions if r.tile in ("radio", "offboard")}
COUNTERFACTUAL = "the-same-loop-offloaded"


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


def test_the_signature_id_is_the_one_the_course_links():
    assert SIGNATURE_STEP_ID == "loop-closes-on-the-robot"


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_stage_that_closes_the_loop():
    """Narration and trace agree at the same moment: targets leave on the
    bus, the ledger is inside the period, and both counters read zero."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "actuate"
    assert trace[i].label == "Joint targets leave on the CAN bus"
    assert "The loop closes" in trace[i].description
    assert trace[i].deadlines_missed == 0 and trace[i].network_hops_in_loop == 0
    assert trace[i].cumulative_us < PERIOD_US
    # Every stage that does work has run by then: only the slack is left.
    assert [s.phase for s in trace[i + 1:]] == ["slack"]


def test_the_signature_step_lights_the_whole_loop_and_nothing_off_the_robot():
    """The lit path is every region any stage of the cycle passed data
    through, and the camera holds all of it plus the unused radio."""
    step = STEPS[SIGNATURE_STEP_ID]
    trace = simulate()
    touched = set().union(*(s.active_regions for s in trace))
    data_path = {
        rid for rid in touched
        if BOXES[rid].kind not in {"power", "cooling"}
    }
    assert set(step.region_ids) == set(LOOP_PATH) == data_path
    assert not OFF_ROBOT & set(step.region_ids)
    cam = step.camera
    for rid in [*step.region_ids, "wifi"]:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_only_the_counterfactual_beat_lights_anything_off_the_robot():
    for step in TOUR.steps:
        lit_off = OFF_ROBOT & set(step.region_ids)
        if step.id == COUNTERFACTUAL:
            assert lit_off == OFF_ROBOT
        else:
            assert not lit_off, step.id


def test_the_counterfactual_beat_quotes_the_engines_numbers():
    from app.engine import arithmetic

    a = arithmetic()
    script = STEPS[COUNTERFACTUAL].script
    for n in (a.offloaded_total_us, a.period_us, a.break_even_round_trip_us,
              a.round_trip_us, a.remote_inference_us):
        assert f"{n:,}" in script, n
    assert "illustrative" in script
    # It follows the signature beat and sits on the same trace step.
    ids = list(STEPS)
    assert ids.index(COUNTERFACTUAL) == ids.index(SIGNATURE_STEP_ID) + 1


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["a-chunk-of-actions"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "act"
    assert "gpu" in step.region_ids


def test_layers_put_the_module_deepest_and_the_world_outermost():
    layers = layer_map(ANATOMY)
    for r in ANATOMY.regions:
        if r.tile == "module":
            assert layers[r.id] == 2, r.id
        elif r.tile in ("radio", "offboard"):
            assert layers[r.id] == 0, r.id
        else:
            assert layers[r.id] == 1, r.id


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
    assert base["tour"]["steps"][0]["id"] == "a-robot-and-its-computer"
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


def test_loop_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/loop?level=1").json()
    last = body["trace"][-1]
    for key in ("deadlinesMissed", "networkHopsInLoop", "cumulativeUs",
                "slackUs", "energyUj", "moduleWatts", "cfCumulativeUs",
                "cfDeadlinesMissed", "cfNetworkHops", "cfOverrunUs"):
        assert key in last, key
    assert last["deadlinesMissed"] == 0 and last["networkHopsInLoop"] == 0
    assert last["cfDeadlinesMissed"] == 1 and last["cfNetworkHops"] == 2
    assert body["arithmetic"]["periodUs"] == 50_000
    assert body["arithmetic"]["breakEvenRoundTripUs"] == 14_300
    assert len(body["arithmetic"]["powerModes"]) == 5
    assert body["introTitle"] and body["intro"]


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


def test_the_correct_choice_is_the_ledger_total_the_trace_reaches():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "46,900" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "46,900 µs against a 50,000 µs period" in state.description
    assert "The offloaded ledger stands at 65,700 µs" in state.description
    assert 46_900 < PERIOD_US == 50_000
    assert "46,900" in q.explanation and "65,700" in q.explanation
