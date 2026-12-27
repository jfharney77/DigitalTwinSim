"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Cybersecurity Suite's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import COMPROMISED, SHARES, USERS, simulate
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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_lockout():
    """The narration and the trace say the same thing at the same moment:
    one account is denied and nobody else is interrupted."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "The account is cut off; the cluster keeps serving"
    assert state.phase == "lockout"
    assert state.denied_users == [COMPROMISED]
    assert trace[step.trace_cursor - 1].denied_users == []
    assert state.unaffected_users_interrupted == 0
    assert state.files_encrypted > 0
    # Every bystander, every share and the cluster are lit; the denied
    # account is not.
    assert COMPROMISED not in step.region_ids
    assert {u for u in USERS if u != COMPROMISED} <= set(step.region_ids)
    assert set(SHARES) <= set(step.region_ids) and "onefs" in step.region_ids
    assert set(step.region_ids) <= set(state.active_regions)


def test_the_signature_frames_every_identity_and_the_cluster():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in [*USERS, *SHARES, "onefs"]:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_compromised_account_is_never_lit_while_denied():
    trace = simulate()
    for step in TOUR.steps:
        if trace[step.trace_cursor].denied_users:
            assert COMPROMISED not in step.region_ids, step.id


def test_the_gap_and_vault_are_dark_on_the_vault_beat():
    step = STEPS["vault-stays-shut"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "vaulthold" and state.vault_replication_held
    assert "air-gap" not in step.region_ids and "vault" not in step.region_ids
    # ...but both are on camera, so the viewer sees them stay dark.
    boxes = {r.id: r for r in ANATOMY.regions}
    for rid in ("air-gap", "vault"):
        assert _overlap(step.camera, boxes[rid]) > 0, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["cleanup-is-the-long-part"].trace_cursor
    assert trace[longest].phase == "restore"


def test_the_watcher_beat_goes_beneath_the_cluster():
    step = STEPS["watcher-beside-the-path"]
    assert simulate()[step.trace_cursor].phase == "signal"
    assert {"audit-stream", "detector"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_lit_regions_are_lit_in_the_trace():
    """A beat never lights something the trace step it points at does not."""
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
    assert base["tour"]["steps"][0]["id"] == "one-cluster-many-identities"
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


def test_the_slow_beat_quotes_the_slow_model():
    """DCI-228: the beat's figures are the model's, and it says they are
    estimates."""
    from app.slow import DEFAULT_PROFILE, files_per_day

    step = STEPS["slow-enough-to-pass"]
    assert simulate()[step.trace_cursor].phase == "vaultsync"
    assert f"{files_per_day(DEFAULT_PROFILE, 'rate')[0]:,}" in step.script
    assert f"{sum(files_per_day(DEFAULT_PROFILE, 'daily-total')):,}" in step.script
    assert "Estimates" in step.script and "not Dell's detector" in step.script


def test_the_tour_says_what_the_product_does_not_do():
    last = TOUR.steps[-1].script
    assert "Multi-Party Authorization" in last and "illustrative" in last
    assert "DellCyberDetect" in STEPS["watcher-beside-the-path"].script


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/incident?level=5").json()
    assert body["compromisedUser"] == COMPROMISED
    assert set(body["access"]) == set(USERS)
    assert body["trace"][-1]["unaffectedUsersInterrupted"] == 0
    assert body["trace"][5]["deniedUsers"] == [COMPROMISED]
    assert body["trace"][5]["filesEncrypted"] == 640
    assert body["trace"][-1]["filesRestoredFromEventSnapshot"] == 160
    assert body["trace"][-1]["filesRestoredFromScheduledSnapshot"] == 480
    assert body["introTitle"]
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


def test_the_answer_is_the_identity_lock_the_signature_step_shows():
    """The correct choice leaves Finance A working, which is what the pinned
    trace step computes from its denied list."""
    reg = registry()
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.unaffected_users_interrupted == 0 and state.cluster_serving
    assert state.users_with_access == state.users_total - 1
    assert "Finance A keeps working" in right.text and "identity" in right.text
    assert "Finance A is in the same groups" in reg[state.description][3]
    assert "Finance A is in the same groups" in q.explanation
