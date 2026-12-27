"""Failure scenario: the startup probe is shorter than the cold start.

A third pure trace over the same map, built from the engine's own profile and
timing arithmetic. Nothing in ``engine.py`` changes. An orchestrator that
watches a startup probe gives the container ``period x failureThreshold``
seconds to answer readiness, then kills it and starts another. On host B the
engine's cold start is 534 s and its warm start 54 s, so a 300 s budget kills
the first attempt. What the next attempt finds depends on where the cache is.

``CACHE_MODES``:

* ``container`` - the cache is in the container's own filesystem, so every
  restarted container starts empty (``engine.run(persistent_cache=False)``).
  A Kubernetes ``emptyDir`` volume is not this case: it outlives a container
  restart, so it behaves as a volume here.
* ``volume-resume`` - the cache is on a volume and a cut-off download carries
  on from where it stopped. Assumption.
* ``volume-restart`` - the cache is on a volume and a cut-off download is
  fetched again from zero; a download that finished is kept. Assumption.

Which of the last two NIM does is not published on the pages read, so both
are offered and labelled. The twin treats a profile's files as one download.

The budget leaves ``initialDelaySeconds`` out, and the delay Kubernetes puts
between restarts is not on the clock. Every second and gigabyte is the
twin's, so the thresholds are too.

Same purity rule as the engine (AST-checked in ``tests/test_probe.py``): no
FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from .engine import (
    DETECT_SECONDS,
    DOWNLOAD_GB_PER_SECOND,
    GB,
    HOST_A,
    HOST_B,
    MANIFEST,
    PROXY_SECONDS,
    SELECT_SECONDS,
    describe,
    download_seconds,
    load_seconds,
    profile_files_gb,
    select_profile,
    verdicts,
)
from .leveling import L
from .models import (
    ProbeAttempt,
    ProbeDefault,
    ProbeHost,
    ProbeOption,
    ProbeReadout,
    ProbeState,
    ScenarioInfo,
    SourceLink,
)

SCENARIO_ID = "probe-too-short"

PHASE_ORDER = ["stopped", "select", "killed", "ready", "stuck"]

PERIOD_SECONDS = 10
#: The scenario's budget, 30 failures at 10 s: the figures in the Kubernetes
#: documentation's startup probe example. It is a value an operator writes,
#: not a NIM default.
FAILURE_THRESHOLD = 30
MAX_FAILURE_THRESHOLD = 120

#: The NIM Operator's default startup probe, read in its source.
OPERATOR_PERIOD_SECONDS = 10
OPERATOR_FAILURE_THRESHOLD = 120
OPERATOR_INITIAL_DELAY_SECONDS = 30
#: The nim-llm Helm chart's default, as the NIM 2.1.6 Helm page states it.
HELM_PERIOD_SECONDS = 30
HELM_FAILURE_THRESHOLD = 120

#: Killed attempts drawn before the trace jumps to the outcome.
SHOWN_KILLS = 3

CACHE_MODES: dict[str, tuple[bool, bool]] = {
    # id: (persistent cache, a cut-off download resumes)
    "container": (False, False),
    "volume-resume": (True, True),
    "volume-restart": (True, False),
}
DEFAULT_CACHE = "container"

#: Proxy, GPU detection and profile selection, before any byte is fetched.
PRELUDE_SECONDS = PROXY_SECONDS + DETECT_SECONDS + SELECT_SECONDS
BYTES_PER_SECOND = int(DOWNLOAD_GB_PER_SECOND * GB)


class Attempt(NamedTuple):
    number: int
    downloaded_bytes: int
    from_cache_bytes: int
    cache_after_bytes: int
    seconds: float  # how long the container lived, or took to become ready
    ready: bool
    killed_during: str  # "startup", "download", "load" or "" when ready


def budget_seconds(period_s: int, failure_threshold: int) -> int:
    return period_s * failure_threshold


def seconds_to_ready(profile: tuple[str, int], cached_bytes: int = 0) -> float:
    """A start's length with ``cached_bytes`` already in the cache."""
    files = profile_files_gb(profile)
    missing_gb = (files * GB - cached_bytes) / GB
    return PRELUDE_SECONDS + download_seconds(missing_gb) + load_seconds(files)


def minimum_threshold(seconds: float, period_s: int = PERIOD_SECONDS) -> int:
    """The smallest failureThreshold whose budget covers ``seconds``."""
    return math.ceil(seconds / period_s)


def run_attempt(
    number: int, profile: tuple[str, int], budget_s: float, cached_bytes: int,
    persistent_cache: bool, resume: bool,
) -> Attempt:
    """One container start under a budget, from what the cache holds."""
    total = profile_files_gb(profile) * GB
    missing = total - cached_bytes
    needed = seconds_to_ready(profile, cached_bytes)
    ready = needed <= budget_s
    window = max(0.0, budget_s - PRELUDE_SECONDS)
    downloaded = min(missing, int(window * BYTES_PER_SECOND))
    held = cached_bytes + downloaded
    if not persistent_cache:
        after = 0
    elif resume or held == total:
        after = held
    else:
        after = cached_bytes  # the partial file is thrown away
    if ready:
        stage = ""
    elif budget_s < PRELUDE_SECONDS:
        stage = "startup"
    else:
        stage = "download" if downloaded < missing else "load"
    return Attempt(
        number, downloaded, cached_bytes, after,
        needed if ready else float(budget_s), ready, stage,
    )


def attempts(
    profile: tuple[str, int], host: dict, budget_s: float,
    persistent_cache: bool, resume: bool,
) -> list[Attempt]:
    """Every attempt until one is ready, or until one leaves the cache as it
    found it, after which each later attempt is that one again."""
    if profile[1] > host["gpu_count"]:
        raise ValueError(f"{describe(*profile)} does not fit {host['name']}")
    out: list[Attempt] = []
    cached = 0
    while True:
        a = run_attempt(len(out) + 1, profile, budget_s, cached, persistent_cache, resume)
        out.append(a)
        if a.ready or a.cache_after_bytes == cached:
            return out
        cached = a.cache_after_bytes


def _gb(n: int) -> float:
    return n / GB


# ---- Prose ------------------------------------------------------------------

_CACHE_PHRASE = {
    "container": "the cache is inside the container",
    "volume-resume": "the cache is on a volume and a cut-off download is assumed to resume",
    "volume-restart": "the cache is on a volume and a cut-off download is assumed to start over",
}

_CACHE_NOVICE = {
    "container": (
        "The downloaded files are kept inside the container itself, so when "
        "the container is thrown away they go with it."
    ),
    "volume-resume": (
        "The downloaded files are kept in a folder outside the container, and "
        "this setting assumes a download that was cut off carries on where it "
        "stopped. NVIDIA's pages do not say whether it does."
    ),
    "volume-restart": (
        "The downloaded files are kept in a folder outside the container, but "
        "this setting assumes a half-finished download is thrown away and "
        "begun again. NVIDIA's pages do not say what happens."
    ),
}

CACHE_OPTIONS = [
    ProbeOption(id="container", label="Inside the container (lost at each restart)"),
    ProbeOption(id="volume-resume", label="On a volume, download resumes (assumption)"),
    ProbeOption(id="volume-restart", label="On a volume, download starts over (assumption)"),
]


def _stopped_text(threshold: int, budget: int, cache: str, cold: float) -> str:
    phrase = _CACHE_PHRASE[cache]
    return L(
        novice=(
            "This time a program that manages containers starts this one on "
            "host B, the server with two 48 GB graphics processors. It has "
            "been told how patient to be: it asks 'are you ready?' every "
            f"{PERIOD_SECONDS} seconds, and after {threshold} unanswered "
            f"questions, {budget} seconds, it gives up, kills the container "
            "and starts a fresh one. That check is called a startup probe. "
            f"{_CACHE_NOVICE[cache]}"
        ),
        standard=(
            "Host B, with a startup probe on /v1/health/ready: "
            f"failureThreshold {threshold} at periodSeconds {PERIOD_SECONDS}, "
            f"a budget of {budget} s. A cold start here takes {cold:g} s, and "
            f"{phrase}. Nothing is running yet."
        ),
        expert=(
            f"Host B. startupProbe {threshold} x {PERIOD_SECONDS} s = {budget} s "
            f"against {cold:g} s cold; {phrase}."
        ),
    )


def _select_text(threshold: int, budget: int, cache: str, files: int, cold: float) -> str:
    phrase = _CACHE_PHRASE[cache]
    return L(
        novice=(
            "The container starts, looks at the two processors and picks the "
            f"version of the model that suits them: {files} GB of files. It "
            "answers 'yes, I am alive' and 'no, I am not ready'. The clock on "
            f"the startup check is already running: {budget} seconds allowed "
            f"({threshold} questions), {cold:g} seconds needed for a first "
            f"start. In this run {phrase}."
        ),
        standard=(
            f"Attempt 1. The selector takes vllm-bf16-tp2-pp1, {files} GB. "
            "Liveness answers 200 and readiness does not. The probe will "
            f"allow {budget} s ({threshold} failures); the download and load "
            f"need {cold:g} s from an empty cache, and {phrase}."
        ),
        expert=(
            f"Attempt 1: bf16 tp2, {files} GB. Budget {budget} s "
            f"({threshold} failures), need {cold:g} s; {phrase}."
        ),
    )


def _killed_text(a: Attempt, threshold: int, budget: int, cache: str, files: int) -> str:
    phrase = _CACHE_PHRASE[cache]
    got, had, kept = _gb(a.downloaded_bytes), _gb(a.from_cache_bytes), _gb(a.cache_after_bytes)
    where = {
        "startup": "before the download began",
        "download": "in the middle of the download",
        "load": "while the weights were loading",
    }[a.killed_during]
    return L(
        novice=(
            f"Time runs out on attempt {a.number}. After {budget} seconds "
            f"({threshold} questions) the manager kills the container "
            f"{where}. This attempt began with {had:g} GB of the {files} GB "
            f"already saved and fetched {got:g} GB. What is left for the next "
            f"one: {kept:g} GB. That is because {phrase}. Nobody has been "
            "served."
        ),
        standard=(
            f"Attempt {a.number} is killed at {budget} s, after {threshold} "
            f"failed probes, {where}. It started with {had:g} of {files} GB "
            f"cached, fetched {got:g} GB and leaves {kept:g} GB behind: "
            f"{phrase}."
        ),
        expert=(
            f"Attempt {a.number}: killed at {budget} s ({threshold} failures) "
            f"{where}. Had {had:g}, fetched {got:g}, keeps {kept:g} of "
            f"{files} GB; {phrase}."
        ),
    )


def _ready_text(a: Attempt, threshold: int, budget: int, cache: str, total: float) -> str:
    phrase = _CACHE_PHRASE[cache]
    got, had = _gb(a.downloaded_bytes), _gb(a.from_cache_bytes)
    return L(
        novice=(
            f"Attempt {a.number} answers 'ready' after {a.seconds:g} seconds, "
            f"inside the {budget} seconds allowed ({threshold} questions). It "
            f"found {had:g} GB already saved and fetched {got:g} GB. All "
            f"attempts together downloaded {total:g} GB. This run assumes "
            f"that {phrase}."
        ),
        standard=(
            f"Attempt {a.number} is ready after {a.seconds:g} s, inside the "
            f"{budget} s budget (failureThreshold {threshold}): {had:g} GB "
            f"from cache, {got:g} GB fetched, {total:g} GB fetched across all "
            f"attempts; {phrase}."
        ),
        expert=(
            f"Attempt {a.number}: ready at {a.seconds:g} s of {budget} s "
            f"({threshold}). {had:g} cached + {got:g} fetched, {total:g} GB "
            f"total; {phrase}."
        ),
    )


def _stuck_text(a: Attempt, threshold: int, budget: int, cache: str, total: float) -> str:
    phrase = _CACHE_PHRASE[cache]
    got, had = _gb(a.downloaded_bytes), _gb(a.from_cache_bytes)
    return L(
        novice=(
            f"Attempt {a.number} ends exactly as the next one will, and the "
            f"one after that. Each starts with {had:g} GB saved, fetches "
            f"{got:g} GB and is killed after {budget} seconds ({threshold} "
            f"questions). {total:g} GB have been downloaded so far and not one "
            "request has been answered. Nothing will change until someone "
            "changes the settings: allow more time, or keep the files where "
            f"they survive. In this run {phrase}."
        ),
        standard=(
            f"Never ready. Attempt {a.number} and every later one start with "
            f"{had:g} GB cached, fetch {got:g} GB and are killed at {budget} s "
            f"(failureThreshold {threshold}); {phrase}. {total:g} GB fetched "
            "so far, 0 requests served. It ends when the probe or the cache "
            "is changed."
        ),
        expert=(
            f"Loop from attempt {a.number}: {had:g} cached, {got:g} fetched, "
            f"kill at {budget} s ({threshold}); {phrase}. {total:g} GB so far, "
            "0 served."
        ),
    )


# ---- Scenario copy ----------------------------------------------------------

_HELM = SourceLink(
    label=(
        "NVIDIA: NIM for LLMs and VLMs 2.1.6, Helm and Kubernetes (chart "
        "startup probe: 120 failures at 30 s)"
    ),
    url="https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/kubernetes-deployment/helm-k8s.html",
)
_OPERATOR = SourceLink(
    label=(
        "NVIDIA: NIM for LLMs and VLMs 2.1.6, NIM Operator Deployment "
        "(default startup probe, NIMCache)"
    ),
    url="https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/kubernetes-deployment/nim-operator-deployment.html",
)
_OPERATOR_SOURCE = SourceLink(
    label="NVIDIA k8s-nim-operator source: GetDefaultStartupProbe",
    url="https://github.com/NVIDIA/k8s-nim-operator/blob/4e061ef9486679611b706708e6c05fb35222591c/api/apps/v1alpha1/nimservice_types.go",
)
_K8S_PROBE = SourceLink(
    label="Kubernetes: Configure Liveness, Readiness and Startup Probes",
    url="https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/",
)
_K8S_EMPTYDIR = SourceLink(
    label="Kubernetes: Volume types (emptyDir survives a container crash)",
    url="https://kubernetes.io/docs/reference/storage/volume-types/",
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="The startup probe is too short",
    summary=L(
        novice=(
            "The system that runs the container has been told to wait only "
            "five minutes for it to say it is ready. A first start on the "
            "second server takes almost nine, nearly all of it downloading. "
            "So the system kills it and tries again, and whether that ever "
            "works depends on whether the downloaded files survive."
        ),
        standard=(
            "A startup probe of 30 failures at 10 s gives 300 s. That passes "
            "a cold start on host A (279 s) and kills one on host B (534 s). "
            "Whether host B ever becomes ready depends on where the cache is."
        ),
        expert=(
            "startupProbe 30 x 10 s: host A 279 s passes, host B 534 s is "
            "killed. Recovery depends on cache persistence."
        ),
    ),
    what_fails=(
        "The orchestrator kills the container before it is ready and starts "
        "another. With the cache inside the container each attempt downloads "
        "the same bytes from zero, for ever, and 0 requests are served."
    ),
    what_holds=(
        "The profile chosen is the same on every attempt and the application "
        "changes nothing. A budget that covers the warm start (54 s on host "
        "B) recovers if the cache survives and the download resumes."
    ),
    basis=(
        "This is a budget an operator sets, not a NIM default. NIM's own "
        "defaults are generous: the NIM Operator waits 30 s and then allows "
        "120 failures at 10 s, about 20 minutes, and the Helm page gives 120 "
        "failures at 30 s, about an hour. Both pass this twin's two cold "
        "starts. 30 at 10 s is the example in the Kubernetes documentation. "
        "The operator's NIMCache also downloads in a separate job before the "
        "container starts, which keeps the download out of the probe's "
        "budget. Whether an interrupted NIM download resumes is not published "
        "on the pages read, so both answers are offered and labelled. The "
        "thresholds come from this twin's illustrative 1 Gb/s link, 60 GB "
        "profile and load rate, not from measured NIM start times. The budget "
        "here leaves initialDelaySeconds out, and the delay Kubernetes adds "
        "between restarts is not on the clock."
    ),
    sources=[_OPERATOR_SOURCE, _OPERATOR, _HELM, _K8S_PROBE, _K8S_EMPTYDIR],
)


# ---- The trace --------------------------------------------------------------


def _profile(host: dict) -> tuple[str, int]:
    profile = select_profile(host)
    if profile is None:
        raise ValueError(f"no profile fits {host['name']}")
    return profile


def run_probe(
    failure_threshold: int = FAILURE_THRESHOLD, cache: str = DEFAULT_CACHE
) -> list[ProbeState]:
    """The trace on host B: the probe is set, then attempts until one is
    ready or the loop is plain. At most ``SHOWN_KILLS`` killed attempts are
    drawn before the outcome; the totals still count the ones not drawn."""
    persistent, resume = CACHE_MODES[cache]
    host = HOST_B
    profile = _profile(host)
    selected = describe(*profile)
    files = profile_files_gb(profile)
    budget = budget_seconds(PERIOD_SECONDS, failure_threshold)
    runs = attempts(profile, host, budget, persistent, resume)
    will_be_ready = runs[-1].ready

    # The outcome step: the ready attempt, or the first repeating attempt
    # that is not among the ones drawn.
    last = len(runs) if will_be_ready else max(len(runs), SHOWN_KILLS + 1)
    while len(runs) < last:
        runs.append(run_attempt(
            len(runs) + 1, profile, budget, runs[-1].cache_after_bytes,
            persistent, resume,
        ))
    drawn = [a for a in runs[:-1] if a.number <= SHOWN_KILLS] + [runs[-1]]

    states: list[ProbeState] = []
    shown = verdicts(host)

    def add(phase: str, label: str, description: str, active: list[str],
            cost: int, **fields) -> None:
        seen = phase != "stopped"
        base = dict(
            application_code_changes=0, bytes_downloaded_on_restart=0,
            host=host["name"],
            gpu_count=host["gpu_count"] if seen else 0,
            gpu_memory_gb_each=host["gpu_memory_gb"] if seen else 0,
            container_starts=0,
            profiles=shown if seen else [],
            profiles_in_manifest=len(MANIFEST),
            profiles_compatible=sum(v.fit == "compatible" for v in shown) if seen else 0,
            selected_profile=selected if seen else "",
            profile_files_gb=files if seen else 0,
            downloaded_this_start_gb=0, served_from_cache_gb=0, cache_gb=0,
            downloaded_total_gb=0, weights_in_gpu_memory_gb=0,
            proxy_up=False, backend_up=False, live=False, ready=False,
            requests_served=0, seconds_to_ready=0, clock_seconds=0,
            attempt=0, attempt_seconds=0, missing_gb=0, probe_killed=False,
            failure_threshold=failure_threshold,
            period_seconds=PERIOD_SECONDS, budget_seconds=budget,
        )
        base.update(fields)
        states.append(ProbeState(
            step=len(states), phase=phase, label=label,
            description=description, active_regions=active, cycle_cost=cost,
            **base,
        ))

    cold = seconds_to_ready(profile)
    add(
        "stopped",
        f"Probe set: {failure_threshold} x {PERIOD_SECONDS} s = {budget} s to become ready",
        _stopped_text(failure_threshold, budget, cache, cold),
        ["manifest"], 1,
    )
    # The smallest budget the slider allows (10 s) outlasts the prelude, so
    # attempt 1 always gets as far as selecting.
    add(
        "select", "Attempt 1: live, not ready, and the probe is counting",
        _select_text(failure_threshold, budget, cache, files, cold),
        ["proxy", "manifest", "selector", "gpu"], 2,
        container_starts=1, proxy_up=True, live=True, attempt=1,
        attempt_seconds=PRELUDE_SECONDS, clock_seconds=PRELUDE_SECONDS,
        missing_gb=files,
    )

    for a in drawn:
        earlier = runs[: a.number - 1]
        fetched = sum(r.downloaded_bytes for r in earlier) + a.downloaded_bytes
        on_restart = fetched - runs[0].downloaded_bytes
        clock = sum(r.seconds for r in earlier) + a.seconds
        active = ["proxy", "selector", "gpu"]
        if a.downloaded_bytes:
            active += ["downloader", "edge", "registry"]
        if persistent and (a.downloaded_bytes or a.from_cache_bytes):
            active.append("cache")
        if a.ready or a.killed_during == "load":
            active.append("backend")
        common = dict(
            container_starts=a.number, attempt=a.number,
            attempt_seconds=a.seconds, clock_seconds=clock,
            bytes_downloaded_on_restart=on_restart,
            downloaded_this_start_gb=_gb(a.downloaded_bytes),
            served_from_cache_gb=_gb(a.from_cache_bytes),
            missing_gb=_gb(files * GB - a.from_cache_bytes - a.downloaded_bytes),
            downloaded_total_gb=_gb(fetched),
        )
        total = _gb(fetched)
        if a.ready:
            add(
                "ready", f"Attempt {a.number}: ready after {a.seconds:g} s of {budget} s",
                _ready_text(a, failure_threshold, budget, cache, total),
                active, 4,
                proxy_up=True, backend_up=True, live=True, ready=True,
                weights_in_gpu_memory_gb=files, seconds_to_ready=a.seconds,
                # A cache inside the container is not on the host.
                cache_gb=files if persistent else 0, **common,
            )
            continue
        repeats = a is runs[-1]
        add(
            "stuck" if repeats else "killed",
            (
                f"Never ready: attempt {a.number} and every later one end the same way"
                if repeats else
                f"Attempt {a.number}: killed at {budget} s with "
                f"{_gb(a.from_cache_bytes + a.downloaded_bytes):g} of {files} GB"
            ),
            (_stuck_text if repeats else _killed_text)(
                a, failure_threshold, budget, cache,
                total if repeats else files,
            ),
            active, 3 if repeats else 4,
            probe_killed=True, cache_gb=_gb(a.cache_after_bytes), **common,
        )
    return states


def readout(
    failure_threshold: int = FAILURE_THRESHOLD, cache: str = DEFAULT_CACHE
) -> ProbeReadout:
    """The calculator beside the trace: both hosts against this budget, every
    attempt on host B, and NIM's published defaults."""
    persistent, resume = CACHE_MODES[cache]
    budget = budget_seconds(PERIOD_SECONDS, failure_threshold)
    hosts = []
    for host in (HOST_A, HOST_B):
        profile = _profile(host)
        cold = seconds_to_ready(profile)
        warm = seconds_to_ready(profile, profile_files_gb(profile) * GB)
        runs = attempts(profile, host, budget, persistent, resume)
        hosts.append(ProbeHost(
            host=host["name"],
            profile=describe(*profile),
            cold_seconds=cold,
            warm_seconds=warm,
            minimum_threshold=minimum_threshold(cold),
            minimum_threshold_warm=minimum_threshold(warm),
            ready_on_attempt=runs[-1].number if runs[-1].ready else 0,
            attempts=[
                ProbeAttempt(
                    number=a.number,
                    downloaded_gb=_gb(a.downloaded_bytes),
                    from_cache_gb=_gb(a.from_cache_bytes),
                    seconds=a.seconds,
                    ready=a.ready,
                )
                for a in runs
            ],
        ))
    return ProbeReadout(
        failure_threshold=failure_threshold,
        period_seconds=PERIOD_SECONDS,
        budget_seconds=budget,
        cache=cache,
        scenario_failure_threshold=FAILURE_THRESHOLD,
        max_failure_threshold=MAX_FAILURE_THRESHOLD,
        cache_options=CACHE_OPTIONS,
        hosts=hosts,
        defaults=[
            ProbeDefault(
                source="NIM Operator",
                initial_delay_seconds=OPERATOR_INITIAL_DELAY_SECONDS,
                period_seconds=OPERATOR_PERIOD_SECONDS,
                failure_threshold=OPERATOR_FAILURE_THRESHOLD,
                budget_seconds=budget_seconds(
                    OPERATOR_PERIOD_SECONDS, OPERATOR_FAILURE_THRESHOLD),
            ),
            ProbeDefault(
                source="Helm chart nim-llm",
                initial_delay_seconds=None,
                period_seconds=HELM_PERIOD_SECONDS,
                failure_threshold=HELM_FAILURE_THRESHOLD,
                budget_seconds=budget_seconds(
                    HELM_PERIOD_SECONDS, HELM_FAILURE_THRESHOLD),
            ),
        ],
    )
