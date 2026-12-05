"""The ``no-profile-fits`` scenario: one image on a host no estimate fits.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because nothing
fits, and that adding the scenario left the happy path exactly as it was."""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.nofit as nofit_module
from app.anatomy import ANATOMY
from app.engine import GB, HOST_A, HOST_B, MANIFEST, fallback_profile, select_profile
from app.leveling import variant_for
from app.main import app as api
from app.nofit import (
    DEFAULT,
    HOST_C,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    backend_starts,
    chosen_profile,
    fit_class,
    per_gpu_estimate_gb,
    run_no_fit,
    shortfall_gb,
    simulate_no_fit,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
CLIENT = TestClient(api)

# sha256 of the happy-path trace as served, per reading level, taken before
# the scenario was added (2026-12-04).
HAPPY_SHA256 = {
    1: "af6ea894b5edf35e2e34b1b7ae91942fc2d4c216ecd0e2efb4e0b65eb3c0cec1",
    3: "5f3b6a9fe4780a1b15d965f14177a6c03f53c237fa523b1f5021d05e75f95f22",
    5: "e8e07beeb54c924b83922d64bfe3a047e01ca018d463479fd51eeb75e6cb4b7f",
}


def _digest(trace: list[dict]) -> str:
    blob = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _at(phase: str):
    return next(s for s in simulate_no_fit() if s.phase == phase)


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, want in HAPPY_SHA256.items():
        body = CLIENT.get(f"/api/startup?level={level}").json()
        assert _digest(body["trace"]) == want, f"level {level}"
        assert "scenario" not in body and "ledger" in body
    named = CLIENT.get(f"/api/startup?scenario={DEFAULT.id}").json()
    assert _digest(named["trace"]) == HAPPY_SHA256[3]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_no_fit(), PROFILE)
    assert_deterministic(simulate_no_fit)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(nofit_module)


def test_the_clock_never_runs_backwards():
    clock = [s.clock_seconds for s in simulate_no_fit()]
    assert clock == sorted(clock) and clock[-1] == 318.0


# --- what fails ----------------------------------------------------------------


def test_no_profiles_estimate_fits_the_host():
    assert select_profile(HOST_C) is None
    assert [fit_class(p, HOST_C) for p in MANIFEST] == [
        "incompatible", "incompatible", "low-memory", "incompatible",
    ]
    for s in simulate_no_fit():
        if s.profiles:
            assert s.profiles_compatible == 0, s.step
            assert all(v.fit != "compatible" for v in s.profiles), s.step


def test_a_fallback_is_taken_with_a_shortfall_and_not_refused():
    """NIM 2.1.6: a predicted shortfall is a warning, not a startup
    rejection. The fallback is the engine's own ``fallback_profile``."""
    profile, is_fallback = chosen_profile(HOST_C)
    assert is_fallback and profile == fallback_profile(HOST_C) == ("fp8", 1)
    assert per_gpu_estimate_gb(profile) == 54
    assert shortfall_gb(profile, HOST_C) == 14
    s = _at("select")
    assert s.selected_profile == "vllm-fp8-tp1-pp1" and s.fallback_used
    assert (s.estimated_gb_needed, s.memory_shortfall_gb) == (54, 14)
    assert [v.description for v in s.profiles if v.selected] == ["vllm-fp8-tp1-pp1"]
    assert not _at("detect").fallback_used and _at("detect").selected_profile == ""


def test_the_fallback_is_downloaded_once_and_counted():
    """The plan expected "nothing is downloaded". Under 2.1.6 the fallback
    is fetched, and the trace says how much."""
    d = _at("download")
    assert (d.profile_files_gb, d.downloaded_this_start_gb, d.served_from_cache_gb) == (30, 30, 0)
    assert d.cache_gb == d.downloaded_total_gb == 30
    assert simulate_no_fit()[-1].downloaded_total_gb == 30, "it was fetched twice"


def test_the_backend_fails_at_load_and_the_failure_is_computed():
    assert not backend_starts(("fp8", 1), HOST_C)
    load = _at("load")
    assert load.backend_failures == 1 and not load.backend_up
    assert load.weights_in_gpu_memory_gb == 0
    assert load.clock_seconds - _at("download").clock_seconds == 35
    # The same trace on a host that fits a profile starts, with no fallback.
    for host in (HOST_A, HOST_B):
        ok = run_no_fit(host=host)
        assert ok[-1].ready and ok[-1].backend_failures == 0
        assert not any(s.fallback_used for s in ok)
        assert backend_starts(chosen_profile(host)[0], host)


# --- what must still hold --------------------------------------------------------


def test_the_container_never_reports_ready_and_serves_nothing():
    trace = simulate_no_fit()
    assert not any(s.ready for s in trace)
    assert all(s.requests_served == 0 and s.seconds_to_ready == 0 for s in trace)
    assert all(s.request_path == "" for s in trace)
    assert trace[-1].backend_failures == trace[-1].container_starts == 2


def test_liveness_answers_while_readiness_never_does():
    for s in simulate_no_fit():
        assert s.live == s.proxy_up == (s.phase != "stopped"), s.step
        assert not s.ready, s.step


def test_the_byte_ledger_closes_on_every_step():
    trace = simulate_no_fit()
    past = False
    for s in trace:
        past = past or s.phase == "download"
        if past:
            assert s.downloaded_this_start_gb + s.served_from_cache_gb == s.profile_files_gb, s.step
        else:
            assert s.downloaded_this_start_gb == s.served_from_cache_gb == 0, s.step
        assert s.cache_gb == s.downloaded_total_gb, s.step


def test_the_restart_downloads_nothing_and_that_zero_is_computed():
    trace = simulate_no_fit()
    assert all(s.bytes_downloaded_on_restart == 0 for s in trace)
    r = trace[-1]
    assert (r.profile_files_gb, r.downloaded_this_start_gb, r.served_from_cache_gb) == (30, 0, 30)
    assert r.selected_profile == _at("select").selected_profile
    # With the cache inside the container the same restart fetches it again.
    without = run_no_fit(persistent_cache=False)[-1]
    assert without.bytes_downloaded_on_restart == 30 * GB
    assert without.downloaded_total_gb == 60


def test_both_hero_counters_hold_zero():
    for s in simulate_no_fit():
        assert s.application_code_changes == 0 and s.bytes_downloaded_on_restart == 0


# --- the API -------------------------------------------------------------------


def test_the_endpoint_serves_the_scenario():
    body = CLIENT.get(f"/api/startup?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert "ledger" not in body
    last = body["trace"][-1]
    assert last["ready"] is False and last["backendFailures"] == 2
    assert last["memoryShortfallGb"] == 14 and last["fallbackUsed"] is True
    assert_viz(body)


def test_the_scenarios_are_listed_and_an_unknown_one_is_a_404():
    listed = CLIENT.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT.id, SCENARIO_ID]
    failure = listed[1]
    assert failure["whatFails"] and failure["whatHolds"] and failure["basis"]
    assert CLIENT.get("/api/startup?scenario=no-such-thing").status_code == 404


def test_every_cited_url_is_one_the_twin_already_cites():
    known = {s.url for s in ANATOMY.sources}
    assert {s.url for s in SCENARIO.sources} <= known


def test_the_copy_says_what_changed_from_the_plan():
    """The scenario's own copy states that 2.1.6 downloads the fallback and
    that 2.0.13 would not have."""
    assert "2.0.13" in SCENARIO.basis and "twin's reading" in SCENARIO.basis
    assert "warning" in SCENARIO.basis


def test_the_new_prose_is_leveled():
    for s in simulate_no_fit():
        novice = variant_for(s.description, 1)
        expert = variant_for(s.description, 5)
        assert novice != s.description != expert, s.step
        assert len(novice) > len(expert), s.step
    one = CLIENT.get(f"/api/startup?scenario={SCENARIO_ID}&level=1").json()
    five = CLIENT.get(f"/api/startup?scenario={SCENARIO_ID}&level=5").json()
    assert one["trace"][3]["description"] != five["trace"][3]["description"]
    strip = lambda body: [{k: v for k, v in s.items() if k != "description"} for s in body["trace"]]
    assert strip(one) == strip(five)
    assert one["scenario"]["summary"] != five["scenario"]["summary"]
