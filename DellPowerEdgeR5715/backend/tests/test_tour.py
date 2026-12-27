"""The narrated tour, checked against this twin's own map and trace."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import SIGNATURE_STEP, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
                           module=app.tour, public_dir=PUBLIC)


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_trace_step_making_the_same_claim():
    """The disks set the clock: the beat and the mid-verify step say it at once."""
    assert SIGNATURE_STEP_ID == "the-disks-set-the-clock"
    beat = STEPS[SIGNATURE_STEP_ID]
    assert beat.trace_cursor == SIGNATURE_STEP
    state = simulate()[beat.trace_cursor]
    assert state.phase == "verify" and state.binding == "disks-seek"
    assert state.label == "Verify: 0.6 of 8 cores busy, the rest wait for the disks"
    assert state.cpu_bound_stages == 0
    assert f"{state.cpu_busy_cores:g} of the" in beat.script and "8 cores" in beat.script
    assert f"{state.rate_mbs:,.0f} MB/s" in beat.script
    assert "The disks set the clock" in beat.script
    assert set(beat.region_ids) <= set(state.active_regions)


def test_the_one_question_comes_before_the_signature_beat_and_its_answer_is_the_trace():
    ids = [s.id for s in TOUR.steps]
    asked = [s for s in TOUR.steps if s.question]
    assert len(asked) == 1
    assert ids.index(asked[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    correct = [c.text for c in asked[0].question.choices if c.correct]
    assert correct == ["Less than one."]
    assert simulate()[SIGNATURE_STEP].cpu_busy_cores < 1


def test_each_beat_quotes_the_time_of_the_stage_it_points_at():
    c = simulate()[0].clock
    assert f"{c.ingest_minutes:g} minutes" in STEPS["a-night-in-twelve-minutes"].script
    assert f"{c.restore_hours_per_tb:g} hours a terabyte" in STEPS["a-restore-has-to-seek"].script
    assert f"{c.verify_days:g} days" in STEPS["a-week-to-check-everything"].script
    last = STEPS["four-processors-one-answer"].script
    assert "$3,393.59" in last and "estimate" in last


def test_tour_route_serves_every_level():
    client = TestClient(api)
    for level in LEVELS:
        r = client.get(f"/api/tour?level={level}")
        assert r.status_code == 200
        assert [s["id"] for s in r.json()["tour"]["steps"]] == list(STEPS)


def test_tour_narration_is_registered_for_leveling():
    for step in TOUR.steps:
        assert step.script in registry(), step.id
