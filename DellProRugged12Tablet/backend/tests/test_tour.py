"""The narrated tour, checked against this twin's own map and trace. Shared
rules live in ``twinkit.testing.assert_tour_invariants``; what stays here is
the Pro Rugged 12 Tablet's."""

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


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
        module=app.tour, public_dir=PUBLIC, photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_trace_step_making_the_same_claim():
    """Narration and trace agree: direct sun, the skin limit binds, the
    screen keeps its brightness and the processor gives watts back."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    s = trace[i]
    assert s.phase == "sun"
    assert s.label == "Into the sun: the screen keeps its brightness, the processor gives"
    assert s.limit == "skin" and s.cpu_given_up_w > 0 and s.readable
    assert trace[i - 1].limit == "none"


def test_the_signature_step_lights_all_three_heat_sources():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {"sun", "panel", "soc"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_script_quotes_the_engine():
    s = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{s.cpu_w:.1f} W" in script
    assert f"{s.nits_given:,.0f} nits" in script
    clock = simulate("clock-first")[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert f"{clock.nits_given:.0f} nits" in script


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, step.id
        assert {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert body["tour"]["steps"][0]["id"] == "sealed-from-above"
        assert any(s["id"] == SIGNATURE_STEP_ID for s in body["tour"]["steps"])
