"""Full-trace invariants for the NIM startup engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    DOWNLOAD_GB_PER_SECOND,
    GB,
    HOST_A,
    HOST_B,
    HOST_TOO_SMALL,
    IMAGE,
    MANIFEST,
    PHASES,
    SERVED_MODEL_NAME,
    classify,
    client_request,
    describe,
    download_needed_gb,
    download_seconds,
    eligible,
    estimate_gb,
    fallback_profile,
    ledger,
    load_seconds,
    profile_files_gb,
    request_diff,
    run,
    select_profile,
    simulate,
    verdicts,
    weights_gb,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "stopped", "proxy", "detect", "select", "download", "load",
    "ready", "request", "restart", "rehost", "unchanged",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_KIND = {r.kind: r.id for r in ANATOMY.regions}


def _at(phase: str, trace=None):
    return next(s for s in (trace or simulate()) if s.phase == phase)


def test_trace_invariants():
    assert PHASES == PHASE_ORDER
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# ---- The one idea: the profile is chosen after the GPU is seen -------------


def test_nothing_is_selected_before_the_gpus_are_detected():
    for s in simulate():
        if PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("detect"):
            assert s.gpu_count == 0 and s.profiles == [] and s.selected_profile == ""
        if s.phase == "detect":
            assert s.gpu_count == 1 and s.selected_profile == ""
            assert not any(v.selected for v in s.profiles)
    assert _at("select").selected_profile == "vllm-fp8-tp1-pp1"


def test_the_same_image_selects_a_different_profile_on_different_gpus():
    a, b = select_profile(HOST_A), select_profile(HOST_B)
    assert a == ("fp8", 1) and b == ("bf16", 2)
    assert a != b
    assert _at("select").selected_profile == describe(*a)
    assert _at("rehost").selected_profile == describe(*b)
    assert ledger().profiles_chosen == [describe(*a), describe(*a), describe(*b)]


def test_selection_depends_on_the_hardware_and_on_nothing_else():
    """Same host, same answer: a restart cannot drift to another profile."""
    assert select_profile(HOST_A) == select_profile(dict(HOST_A))
    assert _at("restart").selected_profile == _at("select").selected_profile
    states, book = run(second=HOST_A)
    assert len(set(book.profiles_chosen)) == 1


def test_the_memory_estimate_has_nvidias_four_terms():
    # weights + KV cache + activations + overhead per GPU
    assert weights_gb("bf16") == 60 and weights_gb("fp8") == 30
    assert estimate_gb("bf16", 1) == 60 + 20 + 2 + 2 == 84
    assert estimate_gb("fp8", 1) == 30 + 20 + 2 + 2 == 54
    assert estimate_gb("bf16", 2) == 60 + 20 + 2 + 4 == 86
    assert estimate_gb("fp8", 2) == 56


def test_all_three_fit_classes_occur_on_each_host():
    on_a = {v.description: v.fit for v in verdicts(HOST_A)}
    assert on_a == {
        "vllm-bf16-tp1-pp1": "low-memory",     # 84 GB on an 80 GB GPU
        "vllm-bf16-tp2-pp1": "incompatible",   # wants two GPUs
        "vllm-fp8-tp1-pp1": "compatible",      # 54 GB
        "vllm-fp8-tp2-pp1": "incompatible",
    }
    on_b = {v.description: v.fit for v in verdicts(HOST_B)}
    assert on_b == {
        "vllm-bf16-tp1-pp1": "incompatible",   # 60 GB of weights, 48 GB GPU
        "vllm-bf16-tp2-pp1": "compatible",     # 43 GB per GPU
        "vllm-fp8-tp1-pp1": "low-memory",      # 54 GB on a 48 GB GPU
        "vllm-fp8-tp2-pp1": "compatible",      # 28 GB per GPU
    }
    assert _at("select").profiles_compatible == 1
    assert _at("rehost").profiles_compatible == 2
    assert {v.estimated_gb_per_gpu for v in verdicts(HOST_B)} == {84, 43, 54, 28}


def test_a_fitting_profile_is_preferred_to_a_low_memory_one():
    """NVIDIA 2.1.6: the selector prefers profiles estimated to fit. Both
    hosts have a low-memory profile earlier in the manifest or beside the
    chosen one, and neither start takes it or needs a fallback."""
    for host in (HOST_A, HOST_B):
        chosen = select_profile(host)
        assert classify(*chosen, host) == "compatible"
        assert fallback_profile(host) is None
        selected = [v for v in verdicts(host) if v.selected]
        assert len(selected) == 1 and selected[0].fit == "compatible"
    assert MANIFEST.index(("bf16", 1)) < MANIFEST.index(select_profile(HOST_A))
    assert classify("bf16", 1, HOST_A) == "low-memory"


def test_when_no_estimate_fits_the_fallback_is_attempted_not_refused():
    """NVIDIA 2.1.6: "a compatible fallback when none fit", with warnings
    and not startup rejections. The preferred selection is empty and the
    fallback is a profile the parallelism constraint allows. Which one is
    the twin's reading: low memory before weights-do-not-fit."""
    assert select_profile(HOST_TOO_SMALL) is None
    assert all(v.fit != "compatible" for v in verdicts(HOST_TOO_SMALL))
    fb = fallback_profile(HOST_TOO_SMALL)
    assert fb == ("bf16", 1) and eligible(fb[1], HOST_TOO_SMALL)
    assert classify(*fb, HOST_TOO_SMALL) == "incompatible"
    # A host on which the only eligible near-miss is low memory: 1 x 40 GB.
    mid = {"name": "mid host", "gpu_count": 1, "gpu_memory_gb": 40}
    assert select_profile(mid) is None
    assert fallback_profile(mid) == ("fp8", 1)
    assert classify("fp8", 1, mid) == "low-memory"
    # The fallback never breaks the parallelism constraint.
    for host in (HOST_TOO_SMALL, mid):
        assert fallback_profile(host)[1] <= host["gpu_count"]
    # No GPUs at all: nothing is eligible, so there is no fallback either.
    assert fallback_profile({"name": "cpu", "gpu_count": 0, "gpu_memory_gb": 0}) is None


def test_the_trace_does_not_model_a_start_on_the_fallback():
    with pytest.raises(ValueError, match="fallback"):
        run(first=HOST_TOO_SMALL)


def test_the_image_tag_is_the_release_the_documentation_was_read_at():
    assert IMAGE.endswith(":2.1.6")


def test_the_selected_profile_decides_what_is_downloaded():
    d = _at("download")
    assert d.profile_files_gb == profile_files_gb(("fp8", 1)) == 30
    assert d.downloaded_this_start_gb == 30
    r = _at("rehost")
    assert r.profile_files_gb == profile_files_gb(("bf16", 2)) == 60
    assert r.downloaded_this_start_gb == 60
    # Only the selected profile's files are in a cache: never the manifest's sum.
    assert d.cache_gb == 30 < sum(weights_gb(p) for p, _ in MANIFEST)


# ---- Hero counter one: applicationCodeChanges -------------------------------


def test_application_code_changes_is_zero_on_every_step():
    for s in simulate():
        assert s.application_code_changes == 0, f"step {s.step} ({s.phase})"


def test_the_zero_is_a_diff_of_two_requests_to_two_different_profiles():
    book = ledger()
    a, b = book.request_on_first_host, book.request_on_second_host
    assert request_diff(a, b) == []
    assert book.fields_compared == 6 == len(a)
    assert book.application_code_changes == 0
    # The other half: the hardware and the profile really did change.
    first, _, second = book.starts
    assert first.gpus != second.gpus
    assert first.selected_profile != second.selected_profile
    assert first.profile_files_gb != second.profile_files_gb
    assert a["model"] == SERVED_MODEL_NAME and a["path"] == "/v1/chat/completions"


def test_the_request_carries_nothing_about_the_profile():
    for req in (ledger().request_on_first_host, ledger().request_on_second_host):
        text = repr(req)
        for word in ("fp8", "bf16", "tp1", "tp2", "vllm", "gpu"):
            assert word not in text.lower(), word


def test_counterfactual_a_name_that_carries_the_profile_costs_a_code_change():
    """The diff has teeth: when the served name is profile-specific, as a
    hand-built engine file name is, the request has to change."""
    states, book = run(expose_profile=True)
    assert book.application_code_changes == 1
    assert request_diff(book.request_on_first_host, book.request_on_second_host) == ["model"]
    assert states[-1].application_code_changes == 1
    assert all(s.application_code_changes == 0 for s in states[:-1])


def test_counterfactual_the_same_hardware_twice_is_trivially_zero():
    _, book = run(second=HOST_A)
    assert book.application_code_changes == 0


def test_request_diff_counts_differences():
    a = client_request("m")
    assert request_diff(a, a) == []
    assert request_diff(a, {**a, "port": 9000, "path": "/x"}) == ["path", "port"]


# ---- Hero counter two: bytesDownloadedOnRestart -----------------------------


def test_bytes_downloaded_on_restart_is_zero_on_every_step():
    for s in simulate():
        assert s.bytes_downloaded_on_restart == 0, f"step {s.step} ({s.phase})"


def test_the_restart_demonstrably_restarted_and_served_from_cache():
    r = _at("restart")
    assert r.container_starts == 2 and r.host == HOST_A["name"]
    assert r.profile_files_gb == 30
    assert r.downloaded_this_start_gb == 0 and r.served_from_cache_gb == 30
    assert r.weights_in_gpu_memory_gb == 30 and r.ready
    assert download_needed_gb(("fp8", 1), {"vllm-fp8-tp1-pp1": 30}) == 0
    assert download_needed_gb(("fp8", 1), {}) == 30


def test_counterfactual_without_the_mounted_volume_the_restart_downloads_it_all():
    states, book = run(persistent_cache=False)
    r = _at("restart", states)
    assert r.downloaded_this_start_gb == 30 and r.served_from_cache_gb == 0
    assert r.bytes_downloaded_on_restart == 30 * GB
    assert book.bytes_downloaded_on_restart == 30 * GB
    assert ledger().bytes_downloaded_on_restart_without_volume == 30 * GB
    assert ledger().bytes_downloaded_on_restart == 0


def test_a_new_host_is_a_first_start_not_a_restart():
    """Moving to host B downloads 60 GB, and the counter does not hide it
    by calling it a restart: it is reported as that start's download."""
    r = _at("rehost")
    assert r.host == HOST_B["name"] and r.container_starts == 3
    assert r.downloaded_this_start_gb == 60 and r.served_from_cache_gb == 0
    assert r.bytes_downloaded_on_restart == 0


# ---- The byte ledger, exact -------------------------------------------------


def test_downloaded_plus_cached_equals_the_profile_files():
    for s in simulate():
        if PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("download"):
            assert s.downloaded_this_start_gb + s.served_from_cache_gb == s.profile_files_gb, s.step
        else:
            assert s.downloaded_this_start_gb == 0 and s.served_from_cache_gb == 0


def test_the_cache_holds_exactly_what_was_downloaded_to_it():
    for s in simulate():
        assert s.cache_gb == s.downloaded_total_gb, s.step
    assert [s.cache_gb for s in simulate()] == [0, 0, 0, 0, 30, 30, 30, 30, 30, 60, 60]


def test_the_ledger_agrees_with_the_trace():
    book = ledger()
    assert [(s.host, s.downloaded_gb, s.served_from_cache_gb) for s in book.starts] == [
        ("host A", 30, 0), ("host A", 0, 30), ("host B", 60, 0),
    ]
    for s in book.starts:
        assert s.downloaded_gb + s.served_from_cache_gb == s.profile_files_gb


def test_weights_enter_gpu_memory_only_after_they_are_in_the_cache():
    for s in simulate():
        assert s.weights_in_gpu_memory_gb <= s.cache_gb
    assert _at("download").weights_in_gpu_memory_gb == 0
    assert _at("load").weights_in_gpu_memory_gb == 30


# ---- NVIDIA's documented startup order --------------------------------------


def test_the_proxy_is_up_before_the_backend_and_ready_comes_last():
    trace = simulate()
    first = lambda pred: next(s.step for s in trace if pred(s))
    proxy, backend, ready = (
        first(lambda s: s.proxy_up), first(lambda s: s.backend_up), first(lambda s: s.ready)
    )
    assert proxy < backend < ready
    assert trace[proxy].live and not trace[proxy].ready
    for s in trace:
        assert s.live == s.proxy_up
        if s.ready:
            assert s.backend_up and s.weights_in_gpu_memory_gb == s.profile_files_gb


def test_no_request_is_served_before_ready():
    for s in simulate():
        if not s.ready:
            assert s.requests_served == 0 and s.request_path == ""
    assert _at("request").requests_served == 1
    assert _at("unchanged").requests_served == 2
    assert _at("request").request_path == _at("unchanged").request_path == "/v1/chat/completions"
    assert _at("request").request_model == _at("unchanged").request_model == SERVED_MODEL_NAME


def test_the_registry_is_lit_exactly_when_bytes_are_downloaded():
    registry, edge = BY_KIND["registry"], BY_KIND["edge"]
    for s in simulate():
        downloading = s.phase in ("download", "rehost") and s.downloaded_this_start_gb > 0
        assert (registry in s.active_regions) == downloading, s.step
        assert (edge in s.active_regions) == downloading, s.step
    assert BY_KIND["registry"] not in _at("restart").active_regions


def test_the_application_is_lit_only_when_it_sends_a_request():
    client = BY_KIND["client"]
    for s in simulate():
        assert (client in s.active_regions) == bool(s.request_path), s.step
        if client in s.active_regions:
            assert BY_KIND["proxy"] in s.active_regions


# ---- The honest cost: the first download ------------------------------------


def test_the_first_download_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.index(max(costs)) == _at("download").step
    assert costs.count(max(costs)) == 1


def test_the_download_is_most_of_the_first_start_and_absent_from_the_restart():
    first, restart, moved = ledger().starts
    assert download_seconds(30) == 30 / DOWNLOAD_GB_PER_SECOND == 240
    assert load_seconds(30) == 35
    assert first.seconds_to_ready == 2 + 1 + 1 + 240 + 35 == 279
    assert restart.seconds_to_ready == 2 + 1 + 1 + 0 + 35 == 39
    assert moved.seconds_to_ready == 2 + 1 + 1 + 480 + 50 == 534
    assert download_seconds(30) > first.seconds_to_ready / 2
    assert _at("ready").seconds_to_ready == 279
    assert _at("restart").seconds_to_ready == 39
    assert _at("rehost").seconds_to_ready == 534


def test_the_clock_is_the_sum_of_what_happened():
    trace = simulate()
    assert [s.clock_seconds for s in trace] == [
        0, 2, 3, 4, 244, 279, 279, 282, 321, 855, 858,
    ]
    assert all(b.clock_seconds >= a.clock_seconds for a, b in zip(trace, trace[1:]))


def test_the_prose_quotes_the_numbers_the_engine_computes():
    by = {s.phase: s.description for s in simulate()}
    for phase, numbers in {
        "select": ("84", "54"),
        "download": ("30 GB", "240", "279"),
        "ready": ("279",),
        "restart": ("39", "30 GB"),
        "rehost": ("43", "60 GB", "480", "534"),
        "unchanged": ("six fields",),
    }.items():
        for n in numbers:
            assert n in by[phase], (phase, n)


def test_what_is_the_twins_reading_is_labelled_in_the_trace():
    select = _at("select").description
    assert "this twin's reading" in select
    # The documented half of the ordering is stated beside the twin's half,
    # and the superseded "excluded" wording is dated to the page that had it.
    assert "optimized" in select and "2.1.6" in select
    assert "excluded" in select and "2.0.13" in select
    assert "illustrative" in _at("select").description
    assert "NVIDIA documents" in _at("restart").description
