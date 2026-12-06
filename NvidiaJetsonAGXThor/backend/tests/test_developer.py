"""The developer-engine scenario (app/developer.py): the twin's default
trace until 5 December 2026, kept selectable after DCI-020 moved the default
to NVIDIA's own published figure.

The strongest check here is the first: the scenario's trace is byte-identical
to the digests the former default was pinned to, at reading levels 1, 3 and
5. Nothing about the old trace was lost or retouched when it stopped being
the default.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.developer import (
    DEV_ACT_US,
    DEV_REASON_US,
    SCENARIO,
    SCENARIO_ID,
    arithmetic,
    simulate_developer_engine,
)
from app.engine import PERIOD_US, simulate
from app.main import app
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["tick", "sense", "ingest", "reason", "act", "check", "actuate", "slack"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

# sha256 of the default trace as served before DCI-020 (the values
# tests/test_scenarios.py pinned on 4 December 2026).
FORMER_DEFAULT_SHA256 = {
    1: "a80c149f8f5b24c6d30c975278569d05eee48b3cb975a4a31ee67ccb102b499d",
    3: "ddc91634c15ea8a09e261937e315e284563527b810a690e4e98dfc0d1c9c3edc",
    5: "e287fc318023762c6ee4ee8fdcd20ded8cdb10829da01a93b125d5fbd5fcae51",
}


def _digest(trace) -> str:
    blob = json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def test_the_scenario_is_the_former_default_byte_for_byte():
    client = TestClient(app)
    for level, want in FORMER_DEFAULT_SHA256.items():
        body = client.get(f"/api/loop?scenario={SCENARIO_ID}&level={level}").json()
        assert body["scenario"]["id"] == SCENARIO_ID
        assert _digest(body["trace"]) == want, f"level {level}"


def test_trace_invariants():
    assert_trace_invariants(simulate_developer_engine(), PROFILE)
    assert_deterministic(simulate_developer_engine)


def test_the_module_is_as_pure_as_the_engine():
    import app.developer as developer_module

    assert_engine_is_pure(developer_module, also_ban=("random",))


def test_the_figures_are_the_developers_and_the_loop_closes_by_two_milliseconds():
    by_phase = {s.phase: s for s in simulate_developer_engine()}
    assert by_phase["reason"].duration_us == DEV_REASON_US == 15_000
    assert by_phase["act"].duration_us == DEV_ACT_US == 26_000
    a = arithmetic()
    assert a.onboard_inference_us == 41_000 and a.remote_inference_us == 13_000
    assert a.work_us == 48_000 and a.slack_us == 2_000
    assert a.offloaded_total_us == 54_000 and a.offloaded_overrun_us == 4_000
    assert a.break_even_round_trip_us == 26_000
    assert a.energy_per_cycle_uj == 5_162_500 and a.actions_per_chunk == 16
    trace = simulate_developer_engine()
    assert sum(s.duration_us for s in trace) == PERIOD_US
    assert all(s.deadlines_missed == 0 and s.network_hops_in_loop == 0 for s in trace)
    assert trace[-1].cf_deadlines_missed == 1 and trace[-1].cf_network_hops == 2


def test_it_differs_from_the_default_only_in_the_model_stages_and_what_follows():
    """Tick, sense and ingest are the default's own stages."""
    default = {s.phase: s for s in simulate()}
    for s in simulate_developer_engine():
        if s.phase in ("tick", "sense", "ingest"):
            assert s == default[s.phase], s.phase
    assert default["reason"].duration_us != DEV_REASON_US


def test_the_scenario_says_whose_figure_it_is():
    assert "Documented" in SCENARIO.basis and "twin's reading" in SCENARIO.basis
    assert "independent developer" in SCENARIO.basis and "92 ms" in SCENARIO.basis
    assert "not NVIDIA's" in SCENARIO.summary
    anatomy_urls = {src.url for src in ANATOMY.sources}
    assert SCENARIO.sources and {src.url for src in SCENARIO.sources} <= anatomy_urls
