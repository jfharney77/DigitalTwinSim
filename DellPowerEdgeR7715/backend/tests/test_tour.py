"""The narrated tour, checked against this twin's own map and trace."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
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
    """The licence is the server: the beat and the $2,000 step say it at once."""
    assert SIGNATURE_STEP_ID == "the-licence-is-the-server"
    beat = STEPS[SIGNATURE_STEP_ID]
    state = simulate()[beat.trace_cursor]
    assert state.phase == "licence-is-the-server"
    assert state.label == "$2,000 a core: the licence is 96.6% of the yearly cost"
    assert state.licence_per_core_year == 2000 and state.best == "9575f"
    assert f"{state.licence_share_pct:g}%" in beat.script
    assert f"${state.licence_year_usd:,.0f}" in beat.script and f"${state.hardware_year_usd:,.0f}" in beat.script
    assert set(beat.region_ids) <= set(state.active_regions)


def test_the_one_question_comes_before_the_signature_beat_and_its_answer_is_the_trace():
    ids = [s.id for s in TOUR.steps]
    asked = [s for s in TOUR.steps if s.question]
    assert len(asked) == 1
    assert ids.index(asked[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    correct = [c.text for c in asked[0].question.choices if c.correct]
    assert correct == ["More than nine tenths."]
    assert simulate()[6].licence_share_pct > 90


def test_each_beat_names_the_winner_of_the_step_it_points_at():
    t = simulate()
    for step_id in ("free-software-most-cores", "twenty-dollars-moves-it", "an-f-part-takes-over",
                    SIGNATURE_STEP_ID, "sixteen-cores-barely"):
        beat = STEPS[step_id]
        assert t[beat.trace_cursor].best_model in beat.script, step_id
    assert not t[STEPS["no-winner-fits-the-heat-sink"].trace_cursor].fits_default_heatsink


def test_tour_route_serves_every_level():
    client = TestClient(api)
    for level in LEVELS:
        r = client.get(f"/api/tour?level={level}")
        assert r.status_code == 200
        assert [s["id"] for s in r.json()["tour"]["steps"]] == list(STEPS)


def test_tour_narration_is_registered_for_leveling():
    for step in TOUR.steps:
        assert step.script in registry(), step.id
