"""The ``probe-too-short`` scenario (TI-074): a startup probe against the
cold start, over every budget the slider offers and all three caches."""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.probe as probe_module
from app.anatomy import ANATOMY
from app.engine import GB, HOST_A, HOST_B, simulate
from app.leveling import LEVELS, variant_for
from app.main import app as api
from app.nofit import run_no_fit
from app.probe import (
    CACHE_MODES,
    FAILURE_THRESHOLD,
    MAX_FAILURE_THRESHOLD,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    attempts,
    minimum_threshold,
    readout,
    run_probe,
    seconds_to_ready,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
A = ("fp8", 1)
B = ("bf16", 2)


def _b(budget: int, persistent: bool, resume: bool = False):
    return attempts(B, HOST_B, budget, persistent, resume)


def test_the_times_are_the_engines_own():
    starts = [s.seconds_to_ready for s in simulate() if s.seconds_to_ready]
    assert set(starts) == {279, 39, 534}
    assert seconds_to_ready(A) == 279
    assert seconds_to_ready(A, 30 * GB) == 39
    assert seconds_to_ready(B) == 534


def test_the_minimum_thresholds():
    assert (minimum_threshold(279), minimum_threshold(534)) == (28, 54)
    a, b = readout().hosts
    assert (a.minimum_threshold, b.minimum_threshold) == (28, 54)
    for host, profile, row in ((HOST_A, A, a), (HOST_B, B, b)):
        need = row.minimum_threshold
        assert attempts(profile, host, need * 10, False, False)[0].ready
        assert not attempts(profile, host, (need - 1) * 10, False, False)[0].ready


def test_ephemeral_cache_on_host_b_is_never_ready_and_repeats():
    runs = _b(300, False)
    assert len(runs) == 1 and not runs[0].ready
    assert runs[0].cache_after_bytes == 0
    trace = run_probe(30, "container")
    assert not any(s.ready for s in trace)
    assert [s.phase for s in trace] == ["stopped", "select", "killed", "killed", "killed", "stuck"]
    per = [s.downloaded_this_start_gb for s in trace if s.probe_killed]
    assert per == [37, 37, 37, 37]
    assert [s.downloaded_total_gb for s in trace if s.probe_killed] == [37, 74, 111, 148]
    assert trace[-1].bytes_downloaded_on_restart == 111 * GB


def test_resume_on_host_b_is_ready_on_attempt_two():
    runs = _b(300, True, True)
    assert [(a.downloaded_bytes, a.ready) for a in runs] == [
        (37 * GB, False), (23 * GB, True),
    ]
    assert runs[1].seconds == 238
    last = run_probe(30, "volume-resume")[-1]
    assert last.ready and last.phase == "ready" and last.attempt == 2
    assert last.bytes_downloaded_on_restart == 23 * GB
    assert last.clock_seconds == 300 + 238


def test_without_resume_a_cut_off_download_never_finishes():
    trace = run_probe(30, "volume-restart")
    assert not any(s.ready for s in trace)
    assert all(s.cache_gb == 0 for s in trace)


def test_without_resume_a_finished_download_is_kept():
    # Host A at 270 s: the download ends at 244 s and the load is cut off,
    # so the second start is warm.
    runs = attempts(A, HOST_A, 270, True, False)
    assert [a.ready for a in runs] == [False, True]
    assert runs[0].killed_during == "load" and runs[1].seconds == 39
    assert not attempts(A, HOST_A, 270, False, False)[-1].ready


def test_host_a_passes_the_scenario_budget():
    for persistent, resume in CACHE_MODES.values():
        runs = attempts(A, HOST_A, 300, persistent, resume)
        assert [a.ready for a in runs] == [True]


def test_a_warm_restart_passes_any_budget_of_forty_seconds_or_more():
    for budget in range(40, 1201):
        assert seconds_to_ready(A, 30 * GB) <= budget
    for budget in range(40, 300, 7):
        assert attempts(A, HOST_A, budget, True, True)[-1].ready, budget
    # Host B's warm start is 54 s: under that, resuming fills the cache and
    # still never becomes ready.
    stuck = _b(50, True, True)
    assert not stuck[-1].ready and stuck[-1].from_cache_bytes == 60 * GB
    assert _b(60, True, True)[-1].ready


def test_every_budget_and_cache_is_a_sound_trace():
    for cache, (persistent, resume) in CACHE_MODES.items():
        for threshold in range(1, MAX_FAILURE_THRESHOLD + 1):
            trace = run_probe(threshold, cache)
            budget = threshold * 10
            cold = budget >= 534
            eventually = cold or (persistent and resume and budget >= 54) or (
                persistent and not resume and budget >= 484
            )
            assert trace[-1].ready == eventually, (cache, threshold)
            assert trace[-1].phase == ("ready" if eventually else "stuck")
            assert [s.step for s in trace] == list(range(len(trace)))
            order = [PHASE_ORDER.index(s.phase) for s in trace]
            assert order == sorted(order)
            clock = [s.clock_seconds for s in trace]
            assert clock == sorted(clock)
            for s in trace:
                assert s.requests_served == 0 and s.application_code_changes == 0
                assert s.attempt_seconds <= budget
                if s.phase in ("killed", "ready", "stuck"):
                    closed = s.served_from_cache_gb + s.downloaded_this_start_gb + s.missing_gb
                    assert closed == s.profile_files_gb, (cache, threshold, s.step)


def test_a_cache_inside_the_container_never_shows_on_the_host():
    for threshold in (30, 54, 120):
        for s in run_probe(threshold, "container"):
            assert s.cache_gb == 0 and "cache" not in s.active_regions
    assert run_probe(30, "volume-resume")[-1].cache_gb == 60


def test_shared_invariants_and_purity():
    for cache, threshold in (("volume-resume", 30), ("container", 60)):
        trace = run_probe(threshold, cache)
        present = [p for p in PHASE_ORDER if p in {s.phase for s in trace}]
        assert_trace_invariants(trace, TraceProfile(phases=present, anatomy=ANATOMY))
    assert_deterministic(run_probe)
    assert_engine_is_pure(probe_module)


def test_the_default_and_no_fit_traces_do_not_import_the_probe():
    assert simulate()[0].phase == "stopped"
    assert len(run_no_fit()) == 8


def test_the_published_defaults_pass_both_cold_starts():
    for d in readout().defaults:
        assert d.budget_seconds >= 534
    op, helm = readout().defaults
    assert (op.initial_delay_seconds, op.period_seconds, op.failure_threshold) == (30, 10, 120)
    assert (helm.period_seconds, helm.failure_threshold) == (30, 120)
    assert FAILURE_THRESHOLD < op.failure_threshold


def test_the_copy_says_who_set_the_budget_and_what_is_assumed():
    assert "not a NIM default" in SCENARIO.basis
    assert "not published" in SCENARIO.basis
    assert "illustrative" in SCENARIO.basis
    labels = [o.label for o in readout().cache_options]
    assert sum("assumption" in label for label in labels) == 2


def test_the_endpoint_the_list_and_the_slider():
    body = CLIENT.get(f"/api/startup?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID and "ledger" not in body
    assert body["probe"]["budgetSeconds"] == 300
    assert_viz(body)
    listed = [s["id"] for s in CLIENT.get("/api/scenarios").json()]
    assert listed[-1] == SCENARIO_ID
    same = CLIENT.post("/api/probe", json={}).json()
    assert same == body
    more = CLIENT.post(
        "/api/probe", json={"failureThreshold": 54, "cache": "container", "level": 3}
    ).json()
    assert more["trace"][-1]["ready"] is True
    for bad in ({"failureThreshold": 0}, {"failureThreshold": 121},
                {"cache": "nowhere"}, {"nonsense": 1}):
        assert CLIENT.post("/api/probe", json=bad).status_code == 422, bad


def test_every_step_is_leveled_at_every_budget():
    # Building every trace would raise LevelingConflict if two shared a
    # level-3 text with different variants.
    for cache in CACHE_MODES:
        for threshold in range(1, MAX_FAILURE_THRESHOLD + 1):
            for s in run_probe(threshold, cache):
                one, five = variant_for(s.description, 1), variant_for(s.description, 5)
                assert one != s.description != five, (cache, threshold, s.step)
                assert len(one) > len(five), (cache, threshold, s.step)
    for level in LEVELS:
        got = CLIENT.post("/api/probe", json={"level": level}).json()
        assert got["trace"][2]["description"]
