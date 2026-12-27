"""The ``surge`` scenario and the time-axis tour beat (DCI-273).

The default trace and its answer must not move; the surge arrives only on
``?scenario=surge``. Its figures are checked against spikes.py's closed form
and against the independent forward-Euler filter in tools/psu_trip_curve.py.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

import app.surge as surge_module
from app.engine import CPUS, FITTED_CPU, FITTED_GPU, FITTED_PSU, GPUS, PSUS, simulate
from app.leveling import LEVELS
from app.main import app
from app.spikes import surge
from app.tour import TOUR_RESPONSE
from app.surge import (
    BASE_W,
    ROOM_MULTIPLE,
    SEEN_W,
    SURGE_DC_W,
    SURGE_GPU_W,
    TRIP_W,
    simulate_surge,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from tests.test_engine import ANATOMY, PHASE_ORDER

client = TestClient(app)

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "psu_trip_curve.py"
_spec = importlib.util.spec_from_file_location("psu_trip_curve_surge", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

SURGE_PHASES = PHASE_ORDER[:-1] + ["surge", "done"]


STEPS = {s.id: s for s in TOUR_RESPONSE.tour.steps}


def test_pure_and_deterministic():
    assert_engine_is_pure(surge_module)
    assert_deterministic(simulate_surge)


def test_surge_trace_keeps_the_house_invariants():
    assert_trace_invariants(simulate_surge(), TraceProfile(phases=SURGE_PHASES, anatomy=ANATOMY))


def test_the_first_nine_steps_are_the_default_trace():
    default, surged = simulate(), simulate_surge()
    assert [s.model_dump() for s in surged[:9]] == [s.model_dump() for s in default[:9]]
    assert len(surged) == len(default) + 1
    assert [s.phase for s in surged] == SURGE_PHASES


def test_the_surge_step_numbers():
    s = simulate_surge()[9]
    assert s.phase == "surge"
    assert (s.cpu_watts, s.gpu_watts, s.rest_watts) == (250, 780, 90)
    assert SURGE_GPU_W == 1.3 * GPUS[FITTED_GPU].board_w
    assert s.dc_watts == SURGE_DC_W == 1120 and s.headroom_watts == 380
    assert s.over_budget_watts == 0
    assert BASE_W == 940 and TRIP_W == 1800
    assert round(SEEN_W, 1) == 1120.0 and SEEN_W < TRIP_W
    assert round(ROOM_MULTIPLE, 2) == 2.43
    assert simulate()[8].elapsed_seconds < s.elapsed_seconds < simulate_surge()[10].elapsed_seconds


def test_the_surge_matches_the_independent_filter():
    """Forward Euler at 1 µs in tools/psu_trip_curve.py, sharing no code."""
    rating = PSUS[FITTED_PSU].rating_w
    cpu, gpu = CPUS[FITTED_CPU].turbo_w, GPUS[FITTED_GPU].board_w
    seen = tool.spike_peak(rating, cpu, gpu, 1.3, 20.0, 1.0)
    assert abs(seen - SEEN_W) / SEEN_W < 1e-3
    room = tool.trip_multiple(rating, cpu, gpu, 20.0, k=1.2, tau_ms=1.0)
    assert abs(room - ROOM_MULTIPLE) / ROOM_MULTIPLE < 1e-3


def test_the_surge_step_agrees_with_the_spikes_route():
    ex = surge()
    s = simulate_surge()[9]
    assert ex.spike_watts == s.dc_watts and ex.base_watts == BASE_W
    assert ex.threshold_watts == TRIP_W and not ex.trips


def test_the_surge_done_step_reports_the_new_minimum():
    trace = simulate_surge()
    assert min(s.headroom_watts for s in trace) == 380
    for level in LEVELS:
        body = client.get(f"/api/budget?scenario=surge&level={level}").json()
        assert "380" in body["trace"][-1]["description"], level
        assert "1,120" in body["trace"][9]["description"], level


def test_routes():
    default = client.get("/api/budget").json()
    assert client.get("/api/budget?scenario=fitted").json() == default
    body = client.get("/api/budget?scenario=surge").json()
    assert [s["phase"] for s in body["trace"]] == SURGE_PHASES
    assert {k: v for k, v in body.items() if k != "trace"} == {
        k: v for k, v in default.items() if k != "trace"}
    assert client.get("/api/budget?scenario=nope").status_code == 404
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["fitted", "surge"]
    for level in LEVELS:
        listing = client.get(f"/api/scenarios?level={level}").json()
        assert all(s["name"] and s["summary"] for s in listing)


def test_the_time_axis_beat_quotes_the_engines_numbers():
    """No trace cursor (the default trace has no surge step); every figure is
    one spikes.py computes."""
    from app.spikes import spike_build

    step = STEPS["the-margin-has-a-time-axis"]
    assert step.trace_cursor is None
    ids = list(STEPS)
    assert ids.index("the-margin-has-a-time-axis") == ids.index("hours-not-seconds") + 1
    b500 = spike_build("psu-500", "ultra9-285", "rtx-pro-4500")
    by_ms = {c.duration_ms: c.protection_multiple for c in b500.columns}
    assert (round(by_ms[0.1], 2), round(by_ms[10.0], 2)) == (7.73, 1.64)
    for level in (1, 3, 5):
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        (script,) = [s["script"] for s in steps if s["id"] == "the-margin-has-a-time-axis"]
        for figure in ("1,120", "1,800", "7.73", "1.64"):
            assert figure in script, (level, figure)
