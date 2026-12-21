"""The narrated tour against this twin's map and trace."""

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
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour, public_dir=PUBLIC
    )
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_pins_the_trace_step_that_makes_the_same_claim():
    assert SIGNATURE_STEP_ID == "pixels-win-slow-frames-win-fast"
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "55 mm/s: the two panels show the same detail"
    assert state.winner == "tie" and state.q_detail_mm == state.d_detail_mm == 0.2292
    script = STEPS[SIGNATURE_STEP_ID].script
    for needle in ("55.0 mm", "0.2292 mm", "more pixels", "more frames", "0 wrong calls"):
        assert needle in script, needle


def test_the_question_sits_before_the_signature_step_and_matches_it():
    ids = [s.id for s in TOUR.steps]
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    q = asking[0].question
    assert sum(c.correct for c in q.choices) == 1
    assert "AW2725D" in next(c.text for c in q.choices if c.correct)
    assert "55 mm" in q.explanation and "64.2 mm" in q.explanation


def test_the_numbers_the_tour_speaks_are_the_traces():
    trace = simulate()
    for sid, needles in {
        "same-glass-two-ways": ("0.153 mm", "0.2292 mm", "1.5 times"),
        "a-frame-is-held": ("20 mm", "0.083 mm", "0.071 mm"),
        "the-4k-pixel-runs-out": ("36.7 mm", "64.2 mm"),
        "only-frames-count": ("280 / 240", "17%", "2.448 mm", "2.098 mm"),
        "the-graphics-cards-bill": ("1,990,656,000", "1,032,192,000", "1.93", "NvidiaDLSS"),
        "more-than-either-cable-carries": ("estimate", "54.8", "68.6", "25.92", "42.67", "not read"),
    }.items():
        for n in needles:
            assert n in STEPS[sid].script, (sid, n)
    assert trace[STEPS["a-frame-is-held"].trace_cursor].speed_mm_s == 20.0
    assert trace[STEPS["the-4k-pixel-runs-out"].trace_cursor].speed_mm_s == 36.72
    assert trace[STEPS["only-frames-count"].trace_cursor].speed_mm_s == 64.176
    assert trace[STEPS["the-graphics-cards-bill"].trace_cursor].q_pixels_per_s == 1_990_656_000


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants and {1, 3, 5} <= set(variants), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
