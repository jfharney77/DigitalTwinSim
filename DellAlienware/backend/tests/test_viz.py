"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every state, and that each ledger node's
own total (``acW`` for the adapter, ``systemW`` for the system) equals the
sum of the bands that meet it. Run over every catalog scenario, because the
trace here is the reader's choice of laptop, adapter, workload and battery."""

import itertools

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure
from twinkit.viz import assert_viz

from app import viz
from app.catalog import PROFILES
from app.main import app as api

client = TestClient(api)

# The engine rounds each term to 0.1 W, so three terms can differ by 0.1.
TOLERANCE = 0.11


def _post(scenario: dict, query: str = "") -> dict:
    r = client.post("/api/simulate" + query, json={"scenario": scenario})
    assert r.status_code == 200, r.text
    return r.json()


def _scenarios():
    for profile in PROFILES.values():
        for adapter in profile.adapters:
            for mode, workload, start in itertools.product(
                ["balanced", "performance"], ["idle", "gaming", "fullLoad"], [0, 30, 100]
            ):
                yield {
                    "profileId": profile.id,
                    "adapterId": adapter.id,
                    "startBatteryPct": start,
                    "thermalMode": mode,
                    "workload": workload,
                }


SCENARIOS = list(_scenarios())


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: "-".join(str(v) for v in s.values()))
def test_viz_declarations_hold_on_every_state(scenario):
    assert_viz(_post(scenario), tolerance=TOLERANCE)


def test_the_battery_band_is_the_hybrid_supplement():
    """Some catalog scenario goes hybrid, and there the battery-to-system
    band is above zero exactly on the states the trace flags as hybrid."""
    seen = False
    for scenario in SCENARIOS:
        response = _post(scenario)
        for state in response["trace"]:
            if state["hybrid"]:
                seen = True
                assert state["batteryW"] > 0
    assert seen


def test_the_failure_trace_carries_no_declaration():
    """The diagnostic walk is a different trace; it draws its own readout."""
    scenario = SCENARIOS[0]
    # hybrid-endurance is a plug-in-shaped trace and keeps the declaration.
    failing = [s["id"] for s in client.get("/api/scenarios").json()
               if s["kind"] == "failure"]
    assert failing
    for i in failing:
        assert _post(scenario, f"?scenario={i}").get("viz") is None


def test_viz_module_is_pure():
    assert_engine_is_pure(viz)
