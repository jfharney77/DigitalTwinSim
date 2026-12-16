"""The restart paths (TI-103): what a warm reboot skips, and what a DIMM swap
brings back."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    COLD_BOOT,
    DIMM_SWAP,
    TRAINING_LABEL,
    WARM_REBOOT,
    simulate,
    stage_totals,
)
from app.main import app
from app.reboots import SCENARIO_IDS, comparison
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

PHASES = {
    WARM_REBOOT: ["shutdown", "poweron", "post", "boot", "os"],
    DIMM_SWAP: ["shutdown", "off", "standby", "bmc", "poweron", "post", "boot", "os"],
}


@pytest.mark.parametrize("scenario", [WARM_REBOOT, DIMM_SWAP])
def test_trace_invariants(scenario):
    """Phases never regress, every declared one appears, only real regions."""
    assert_trace_invariants(
        simulate(scenario), TraceProfile(phases=PHASES[scenario], anatomy=ANATOMY)
    )
    assert_deterministic(lambda: simulate(scenario))


def test_the_default_is_the_cold_boot():
    assert simulate() == simulate(COLD_BOOT)


def test_warm_reboot_skips_standby_and_bmc_and_keeps_idrac():
    trace = simulate(WARM_REBOOT)
    assert not {s.phase for s in trace} & {"off", "standby", "bmc"}
    assert all("idrac" in s.active_regions for s in trace)
    assert all(s.label != TRAINING_LABEL for s in trace)


def test_dimm_swap_retrains_and_is_no_shorter_than_a_cold_boot():
    trace = simulate(DIMM_SWAP)
    assert any(s.label == TRAINING_LABEL for s in trace)
    assert trace[-1].elapsed_seconds >= simulate()[-1].elapsed_seconds


def test_warm_reboot_is_about_two_minutes_from_reset():
    trace = simulate(WARM_REBOOT)
    reset = next(s for s in trace if s.phase == "shutdown" and s.elapsed_seconds > 0)
    assert 100 <= trace[-1].elapsed_seconds - reset.elapsed_seconds <= 125


def test_stage_totals_add_to_the_last_stamp():
    for path in comparison().paths:
        trace = simulate(path.id)
        assert path.out_of_service_seconds == trace[-1].elapsed_seconds
        assert sum(s.seconds for s in path.stages) == path.out_of_service_seconds
        assert sum(s.share for s in path.stages) == pytest.approx(1)
        assert [(s.id, s.seconds) for s in path.stages] == stage_totals(trace)


def test_routes():
    client = TestClient(app)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == SCENARIO_IDS
    default = client.get("/api/poweron").json()
    assert client.get(f"/api/poweron?scenario={COLD_BOOT}").json() == default
    for scenario in (WARM_REBOOT, DIMM_SWAP):
        body = client.get(f"/api/poweron?scenario={scenario}&level=1").json()
        assert len(body["trace"]) == len(simulate(scenario))
    assert client.get("/api/poweron?scenario=nope").status_code == 404
    assert len(client.get("/api/reboots").json()["paths"]) == 3
