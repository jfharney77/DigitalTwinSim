"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the MX7000's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import REPLACEMENT_TAG, pool_identities, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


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


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_login():
    """The narration and the trace say the same thing at the same moment:
    different hardware in slot 3, presenting the slot's own addresses, with
    all three counters at zero."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "fabric"
    assert state.label == "The new sled logs in with the slot's addresses"
    assert state.sled_tags[2] == REPLACEMENT_TAG
    assert state.slot_identities[2] == pool_identities(3) == trace[0].slot_identities[2]
    assert trace[i - 1].slot_identities[2] == []
    assert state.identities_changed == 0
    assert state.settings_re_entered == 0
    assert state.neighbours_disturbed == 0
    assert state.fabric_logins == 4


def test_the_signature_step_lights_the_login_path_and_is_the_longest_beat():
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert {"profile-s3", "sled-s3", "mezz-s3", "iom-a1", "iom-a2",
            "main-db", "iom-c1", "iom-c2", "san"} == lit
    assert lit <= set(trace[step.trace_cursor].active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_no_midplane_beat_lights_cards_and_ethernet_modules_only():
    step = STEPS["no-midplane"]
    kinds = {r.kind for r in ANATOMY.regions if r.id in step.region_ids}
    assert kinds == {"mezzanine", "fabric"}
    assert "main-db" not in step.region_ids


def test_the_profile_beat_lights_every_profile_and_the_pool():
    step = STEPS["the-slot-owns-the-profile"]
    assert set(step.region_ids) == {f"profile-s{i}" for i in range(1, 5)} | {
        "identity-pool"
    }
    assert simulate()[step.trace_cursor].identities_reserved == 16


def test_the_fault_beat_lights_the_neighbours_and_nothing_of_slot_3():
    trace = simulate()
    step = STEPS["one-sled-fails"]
    state = trace[step.trace_cursor]
    assert state.phase == "fault" and state.slot_states[2] == "failed"
    assert not any(r.endswith("-s3") for r in step.region_ids)
    assert {r.rpartition("-")[2] for r in step.region_ids} == {"s1", "s2", "s4"}


def test_the_empty_slot_beat_lights_only_the_profile():
    trace = simulate()
    step = STEPS["empty-slot-keeps-its-profile"]
    state = trace[step.trace_cursor]
    assert state.phase == "pulled" and state.sled_tags[2] is None
    assert step.region_ids == ["profile-s3"]
    assert state.identities_reserved == 16


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["profile-deployed-on-insert"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "deploy"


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
    assert base["tour"]["steps"][0]["id"] == "eight-bays-one-chassis"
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


def test_the_trace_endpoint_serves_camel_case_and_levels():
    client = TestClient(api)
    body = client.get("/api/replace").json()
    first = body["trace"][0]
    for key in ("slotStates", "sledTags", "slotIdentities", "identitiesReserved",
                "identitiesChanged", "settingsReEntered", "neighboursDisturbed",
                "handsOnActions", "sledsRunning", "fabricLogins", "cycleCost"):
        assert key in first, key
    assert body["introTitle"] and body["intro"]
    assert client.get("/api/replace?level=1").json()["intro"] != body["intro"]
    assert client.get("/api/health").status_code == 200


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


def test_the_correct_choice_is_the_identity_count_the_trace_computes():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None") and "MACs" in right.text and "WWPNs" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.identities_changed == 0
    assert "finds no difference" in state.description
    assert "would have scored four" in state.description
    assert "reads zero" in q.explanation and "scored four" in q.explanation
