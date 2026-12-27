"""The narrated tour, checked against this twin's own map and traces."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.constants import TIME_EXPONENT_HIGH, TIME_EXPONENT_LOW
from app.engine import simulate, time_cost, value_baseline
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
    """Both chips at full demand at once, the 280 W ledger under its rating,
    and the processor held back by heat, not by the adapter."""
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    s = simulate()[i]
    assert s.phase == "burst"
    assert s.label == "The render starts: the brick holds, the shared air trims the burst"
    assert s.cpu_demand_watts == 121.0 and s.gpu_demand_watts == 70.0
    assert s.over_budget_watts == 0 and s.cpu_limited_by == "heat"


def test_the_signature_script_quotes_the_engine():
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    script = STEPS[SIGNATURE_STEP_ID].script
    s280 = simulate()[i]
    s180 = simulate("render-180")[i]
    gpu_first = simulate("render-180-gpu-first")[i]
    assert f"{s280.system_watts:.1f} W" in script
    assert f"{s280.cpu_watts:.1f} W" in script
    assert f"{s180.over_budget_watts:.1f} W" in script
    assert f"{s180.cpu_given_back_watts:.1f} W" in script
    assert gpu_first.gpu_given_back_watts == s180.cpu_given_back_watts


def test_the_signature_script_quotes_the_time_cost():
    trace, baseline = simulate("render-180"), value_baseline("render-180")
    low = time_cost(trace, baseline, TIME_EXPONENT_LOW.value)["cpu"]
    high = time_cost(trace, baseline, TIME_EXPONENT_HIGH.value)["cpu"]
    assert f"{low:.0f} to {high:.0f} s " in STEPS[SIGNATURE_STEP_ID].script


def test_the_signature_step_frames_the_brick_and_both_chips():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {"adapter", "cpu", "gpu"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None and {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert body["tour"]["steps"][0]["id"] == "micro-from-the-side"


def test_scenarios_endpoint_and_unknown_scenario():
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids[0] == "render-280" and "render-180" in ids
    assert client.get("/api/render?scenario=nope").status_code == 404
    body = client.get("/api/render?scenario=render-180").json()
    assert body["adapterRatingWatts"] == 180.0
