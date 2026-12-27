"""The registration-fails scenario: the memory registration is refused.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because the
registration failed, and that adding the scenario left the transfer trace
exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY, SOCKET_PATH
from app.engine import CONTROL_CALLS, SERVERS, TENSOR_GB, simulate
from app.main import app as api
from app.scenarios import (
    DEFAULT_ID,
    PHASE_ORDER,
    PINNABLE_GB,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    TEARDOWN_CALLS,
    simulate_registration_fails,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, region_fields=("failed_regions",))
client = TestClient(api)

# sha256 of the happy-path trace as served, per reading level (json.dumps,
# sort_keys, ensure_ascii=False). First taken before the failure scenario was
# added; retaken on 2026-12-05 when DCI-020 rebuilt the registration time
# from 1,500 ms to 8 ms (see trace_decision.json).
HAPPY_DIGESTS = {
    1: "f6139d2b6a1331b8644dcf3e2e8e21290465d7779858ab1a7f5296c510ea2919",
    2: "365dbdd5cce090ab079446abd13f25c65da30097a8c609707f5916a2e534e742",
    3: "99a1acf5c90a47d2c93f0af56c6e30eada59557077de0cee78667ca9332bd58d",
    4: "971383b90d71996c8795472b13e8a9c921bd2db5cad72f722bc55334b5839eaa",
    5: "f266c71f4efc5193d9de6a0c9ed9a61589031563cbecfb88f740120669e4cdf3",
}


def _digest(trace) -> str:
    text = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_trace_is_byte_identical_at_every_level():
    for level, digest in HAPPY_DIGESTS.items():
        body = client.get(f"/api/transfer?level={level}").json()
        assert _digest(body["trace"]) == digest, f"level {level}"
        assert "scenario" not in body
        assert "failedRegions" not in body["trace"][0]


def test_naming_the_default_scenario_changes_nothing():
    assert (
        client.get("/api/transfer").content
        == client.get(f"/api/transfer?scenario={DEFAULT_ID}").content
    )


# --- the endpoint ------------------------------------------------------------


def test_scenarios_are_listed_and_served():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT_ID, SCENARIO_ID]
    assert [s.id for s in SCENARIOS] == [DEFAULT_ID, SCENARIO_ID]
    body = client.get(f"/api/transfer?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert len(body["trace"]) == len(simulate_registration_fails())
    # The failure fields survive the response model.
    assert body["trace"][2]["failedRegions"] == ["gpu-mem-a", "gpu-mem-b"]
    assert body["trace"][2]["silentFallbacks"] == 0
    for level in range(1, 6):
        r = client.get(f"/api/transfer?scenario={SCENARIO_ID}&level={level}")
        assert r.status_code == 200


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/transfer?scenario=no-such-thing")
    assert r.status_code == 404
    assert "/api/scenarios" in r.json()["detail"]


def test_the_scenario_says_what_is_documented_and_cites_it():
    assert "Documented" in SCENARIO.basis and "reading" in SCENARIO.basis
    cited = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and all(s.url in cited for s in SCENARIO.sources)


def test_the_failure_viz_draws_fields_the_failure_states_carry():
    body = client.get(f"/api/transfer?scenario={SCENARIO_ID}").json()
    for counter in body["viz"]["heroCounters"]:
        assert all(counter["field"] in s for s in body["trace"]), counter["field"]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_registration_fails(), PROFILE)
    assert_deterministic(simulate_registration_fails)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module)


def test_it_starts_and_opens_like_the_happy_path():
    bad, good = simulate_registration_fails(), simulate()
    for i in (0, 1):
        assert bad[i].phase == good[i].phase
        assert bad[i].control_path_kernel_calls == good[i].control_path_kernel_calls
        assert bad[i].elapsed_ms == good[i].elapsed_ms
        assert set(bad[i].active_regions) == set(good[i].active_regions)


# --- what must hold because the registration was refused ---------------------


def test_the_refusal_is_real():
    """Zero bytes proves nothing unless the registration really failed: the
    request is larger than what can be pinned, and nothing is ever pinned."""
    trace = simulate_registration_fails()
    assert TENSOR_GB > PINNABLE_GB > 0
    assert any(s.registration_refused for s in trace)
    assert all(s.requested_gb == TENSOR_GB and s.pinnable_gb == PINNABLE_GB for s in trace)
    assert all(s.pinned_gb == 0 for s in trace)
    refused = [s for s in trace if s.phase == "register"]
    assert refused and all(set(s.failed_regions) == {"gpu-mem-a", "gpu-mem-b"} for s in refused)


def test_zero_bytes_move():
    """The scenario's own invariant, first half."""
    for s in simulate_registration_fails():
        assert s.payload_delivered_gb == 0, f"step {s.step}"
        assert s.messages_completed == 0, f"step {s.step}"
        assert s.link_gbps == 0, f"step {s.step}"
        assert "wire" not in s.active_regions, f"step {s.step}"


def test_nothing_falls_back_silently_to_a_copy_path():
    """Second half: the socket path's counters are zero on every step and no
    region of the socket path that is host memory is ever lit."""
    kind = {r.id: r.kind for r in ANATOMY.regions}
    copy_regions = {
        rid for rid in SOCKET_PATH.region_ids if kind[rid] in {"hostmemory", "kernelstack"}
    }
    assert copy_regions
    for s in simulate_registration_fails():
        assert s.silent_fallbacks == 0
        assert s.host_memory_copies == 0
        assert s.cf_host_memory_copies == 0
        assert s.cf_host_bytes_written_gb == 0
        assert s.cf_kernel_crossings == 0
        assert not copy_regions & set(s.active_regions), f"step {s.step}"


def test_the_connection_is_never_made():
    trace = simulate_registration_fails()
    assert {s.queue_pair_state for s in trace} <= {"none", "reset"}
    assert not {"connect", "armed", "transfer", "complete", "reuse"} & {s.phase for s in trace}


def test_failed_regions_are_never_lit():
    for s in simulate_registration_fails():
        assert not set(s.failed_regions) & set(s.active_regions), f"step {s.step}"


def test_the_control_ledger_counts_the_refused_calls_and_no_deregistration():
    trace = simulate_registration_fails()
    opened = SERVERS * len(CONTROL_CALLS["open"])
    asked = SERVERS * len(CONTROL_CALLS["register"])
    freed = SERVERS * len(TEARDOWN_CALLS)
    assert len(TEARDOWN_CALLS) == len(CONTROL_CALLS["teardown"]) - 1
    assert [s.control_path_kernel_calls for s in trace] == [
        0, opened, opened + asked, opened + asked, opened + asked + freed,
    ]
    assert trace[-1].control_path_kernel_calls == 18
    calls = [s.control_path_kernel_calls for s in trace]
    assert calls == sorted(calls)
