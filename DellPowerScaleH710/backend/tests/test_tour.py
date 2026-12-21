"""The narrated tour (ACTIVE_TWIN_SPEC.md section 6), checked against this
twin's own map and trace. The shared rules live in
``twinkit.testing.assert_tour_invariants``; what stays here is this twin's own."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import FILE_PATH, pools, simulate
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


def test_six_to_nine_beats_exterior_first():
    """The storyboard shape: 6-9 beats, beat one shows the whole cluster at
    layer 0, beat two peels the first layer, the last closes it back up."""
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_shows_both_pools_processors_and_drives():
    """The same-disks-half-the-processor beat lights both hard-disk pools'
    processors and drives and the A310's ceilings, frames all of it, and is
    the deepest layer."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert {"cpu-h710", "cpu-a310", "media-h710", "media-a310", "ceil-a310", "namespace"} <= lit
    cam = step.camera
    for rid in step.region_ids:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_signature_step_pins_the_move_to_the_a310_pool():
    """The narration and the trace say the same thing at the same moment:
    the file reaches the A310 pool, the path is unchanged, and the binding
    ceiling has flipped from disk to processor on an unchanged disk ceiling."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state, before = trace[i], trace[i - 1]
    assert state.phase == "policy-a"
    assert state.label == "The job moves the file to the A310 pool"
    assert state.moved and state.file_pool == "a310" and before.file_pool == "h710"
    assert state.path_changes == 0 and state.file_path == before.file_path == FILE_PATH
    assert (before.read_limiter, state.read_limiter) == ("disk", "cpu")
    assert state.disk_ceiling_mbps == before.disk_ceiling_mbps
    assert state.read_mbps < before.read_mbps
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{before.read_mbps:,}" in script and f"{state.read_mbps:,}" in script
    assert FILE_PATH in script
    assert "The tier is the computer in front of the disks" in state.description
    assert "A tier is the computer in front of the disks" in script


def test_every_beat_pins_the_trace_step_it_narrates():
    trace = simulate()
    want = {
        "cluster-exterior": "ingest",
        "same-sixty-disks": "ingest",
        "file-lands-on-flash": "ingest",
        "policy-moves-it": "policy-h",
        "fans-and-the-disks": "policy-h",
        "three-ceilings": "policy-h",
        SIGNATURE_STEP_ID: "policy-a",
        "read-where-it-lies": "recall",
        "same-path-throughout": "steady",
    }
    assert list(want) == [s.id for s in TOUR.steps]
    for step in TOUR.steps:
        assert trace[step.trace_cursor].phase == want[step.id], step.id


def test_a_beat_that_lights_a_pool_header_agrees_with_the_trace():
    """A beat never lights the ceilings of a pool the file is not on, except
    the signature beat, which compares the pool it left with the one it
    reached."""
    trace = simulate()
    for step in TOUR.steps:
        state = trace[step.trace_cursor]
        ceilings = {r for r in step.region_ids if r.startswith("ceil-")}
        assert ceilings <= {f"ceil-{state.file_pool}"}, step.id


def test_the_same_sixty_disks_beat_quotes_the_engines_drive_count():
    step = STEPS["same-sixty-disks"]
    assert step.region_ids == ["media-h710", "media-a310"]
    by_id = {p.id: p for p in pools()}
    assert by_id["h710"].drives == by_id["a310"].drives == 60
    assert "60" in step.script


def test_the_last_beat_counts_three_moves_and_no_path_change():
    state = simulate()[STEPS["same-path-throughout"].trace_cursor]
    assert (state.moves_done, state.path_changes) == (3, 0)
    assert "Three moves, zero path changes" in STEPS["same-path-throughout"].script


def test_the_longest_stage_is_not_given_a_beat_and_why():
    """The trace's longest stage is six idle months, in which nothing
    happens; the tour's beats on either side (the move in, the move out)
    carry it, and no beat pins a later step before an earlier one."""
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    cursors = [s.trace_cursor for s in TOUR.steps]
    assert longest - 1 in cursors and longest + 1 in cursors


def test_no_photographs():
    """None are licensed for these products, so the tour carries none (the
    template's photo-placement test is deleted for that reason)."""
    assert TOUR.photos == []
    assert app.tour.PHOTO_REGIONS == {}
    assert all(s.photo_id is None for s in TOUR.steps)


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
    assert base["tour"]["steps"][0]["id"] == "cluster-exterior"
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


def test_every_beat_frames_every_region_it_lights():
    """A lit region the camera cuts off is narration pointing at nothing:
    every beat's camera must contain every region it lights."""
    for step in TOUR.steps:
        cam = step.camera
        for rid in step.region_ids:
            r = BOXES[rid]
            assert cam.x - 1e-6 <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, (step.id, rid)
            assert cam.y - 1e-6 <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, (step.id, rid)


def test_scripts_carry_no_internal_labels():
    """Narration is read by people: no 'Signature:' style scaffolding and no
    step numbering, at any level."""
    import re

    reg = registry()
    for step in TOUR.steps:
        for text in reg[step.script].values():
            assert "Signature" not in text, step.id
            assert not re.match(r"\s*(step\s*)?\d+[.:)]", text, re.I), step.id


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


def test_the_correct_choice_is_what_the_trace_shows_at_the_signature_step():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "disk to processor" in right.text
    assert len(q.choices) == 4
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert (trace[i - 1].read_limiter, trace[i].read_limiter) == ("disk", "cpu")
    assert "from disk to processor" in q.explanation
    # The wrong answers are wrong by the engine's own data: same drives,
    # same ports, and the rate does fall.
    by_id = {p.id: p for p in pools()}
    h, a = by_id["h710"], by_id["a310"]
    assert (h.drive_kind, h.drive_tb, h.front_end_gbps) == (a.drive_kind, a.drive_tb, a.front_end_gbps)
    assert a.read_mbps < h.read_mbps


def test_the_fan_beat_quotes_the_vibration_models_figures():
    """DCI-323: the beat's three shares are read off ``vibration.py`` and it
    says they are estimates."""
    import pytest

    from app.leveling import resolve
    from app.vibration import vibration

    step = STEPS["fans-and-the-disks"]
    assert step.region_ids == ["pool-h710", "media-h710"]
    assert vibration("exos-x18", 3.0).worst.write_fraction == pytest.approx(0.981, abs=5e-4)
    for level in (1, 3, 5):
        script = resolve(step.script, level)
        for share in ("98%", "78%", "1.2%"):
            assert share in script, (level, share)
        assert "estimate" in script.lower(), level
