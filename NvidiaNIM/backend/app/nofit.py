"""Failure scenario: no profile's memory estimate fits the host.

A second pure trace over the same map as ``engine.simulate()``, built from
the engine's own profile arithmetic (``verdicts``, ``fallback_profile``,
``estimate_gb``, ``download_needed_gb``). Nothing in ``engine.py`` changes.
The image is started on a third host with one 40 GB GPU. Of the manifest's
four profiles, two need two GPUs, one has weights larger than the GPU, and
one (fp8 on one GPU) has weights that fit and a full estimate that does not.

What NVIDIA documents for NIM for LLMs and VLMs 2.1.6 (read 2026-11-25, see
VERIFICATION.md): memory estimates "guide preference but do not exclude an
otherwise compatible fallback"; "predicted memory shortfalls and
unavailable or stale estimates produce warnings, not startup rejections";
and "NIM attempts to download and start the selected profile without
automatically reducing context length". So the container does not refuse to
start, and it does download. ``NIM_MAX_MODEL_LEN`` overrides the context
length. The 2.0.13 page said instead that profiles which do not fit "are
excluded from selection".

That is why this scenario is not the one its id first suggests. The plan
(future_enhancements/51) expected "nothing is downloaded". Under 2.1.6 the
fallback is downloaded, and the trace counts it: 30 GB, once.

What is this twin's reading: which fallback is tried (a low-memory profile
before one whose weights do not fit); that the backend stops while reserving
memory for the full context after the weights are in (the open-source vLLM
engine refuses to start when its KV cache cannot hold the configured
context length; NIM's pages do not describe the failure); that the proxy
keeps answering the liveness probe afterwards; the restart; and every
gigabyte and second.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .engine import (
    BACKEND_INIT_SECONDS,
    DETECT_SECONDS,
    GB,
    LOAD_GB_PER_SECOND,
    MANIFEST,
    PROXY_SECONDS,
    SELECT_SECONDS,
    classify,
    describe,
    download_needed_gb,
    download_seconds,
    estimate_gb,
    fallback_profile,
    profile_files_gb,
    select_profile,
    verdicts,
)
from .leveling import L
from .models import NoFitState, ScenarioInfo, SourceLink

SCENARIO_ID = "no-profile-fits"
DEFAULT_ID = "startup"

PHASE_ORDER = [
    "stopped", "proxy", "detect", "select", "download", "load", "failed",
    "restart",
]

#: The host: one 40 GB GPU. Illustrative, and not a named GPU model.
HOST_C: dict = {"name": "host C", "gpu_count": 1, "gpu_memory_gb": 40}


def chosen_profile(host: dict) -> tuple[tuple[str, int] | None, bool]:
    """The profile a start on ``host`` takes, and whether it is a fallback.

    A profile whose estimate fits is preferred (``engine.select_profile``).
    When none does, NIM 2.1.6 warns and takes a fallback
    (``engine.fallback_profile``). ``(None, False)`` when nothing passes the
    hardware constraints at all."""
    preferred = select_profile(host)
    if preferred is not None:
        return preferred, False
    fallback = fallback_profile(host)
    return fallback, fallback is not None


def per_gpu_estimate_gb(profile: tuple[str, int]) -> float:
    return estimate_gb(*profile) / profile[1]


def shortfall_gb(profile: tuple[str, int], host: dict) -> float:
    """Gigabytes per GPU by which the full estimate exceeds the GPU."""
    return max(0.0, per_gpu_estimate_gb(profile) - host["gpu_memory_gb"])


def backend_starts(profile: tuple[str, int], host: dict) -> bool:
    """Whether the backend can load the profile at the full context length:
    the whole estimate (weights, KV cache, activations, overhead) has to fit
    in each GPU. The twin's reading; see the module docstring."""
    return shortfall_gb(profile, host) == 0


def weights_load_seconds(gb: int) -> float:
    """Backend start-up plus reading the weights, up to the point of
    failure. The same arithmetic as ``engine.load_seconds``."""
    return BACKEND_INIT_SECONDS + gb / LOAD_GB_PER_SECOND


_PROFILES = SourceLink(
    label=(
        "NVIDIA: NIM for LLMs and VLMs 2.1.6, Model Profiles and Selection "
        "(estimates guide preference; shortfalls produce warnings, not "
        "startup rejections)"
    ),
    url="https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/model-profiles-and-selection.html",
)
_MEMORY = SourceLink(
    label="NVIDIA: NIM for LLMs and VLMs 2.1.6, Troubleshooting: memory",
    url="https://docs.nvidia.com/nim/large-language-models/2.1.6/troubleshooting/memory.html",
)
_ENV = SourceLink(
    label="NVIDIA: NIM for LLMs and VLMs 2.1.6, Environment Variables (NIM_MAX_MODEL_LEN, NIM_MODEL_PROFILE)",
    url="https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/environment-variables.html",
)
_OLD = SourceLink(
    label="NVIDIA: NIM for LLMs 2.0.13, Model Profiles and Selection (profiles that do not fit are excluded)",
    url="https://docs.nvidia.com/nim/large-language-models/2.0.13/deployment/model-profiles-and-selection.html",
)

DEFAULT = ScenarioInfo(
    id=DEFAULT_ID,
    name="One container start (the happy path)",
    summary=(
        "One image started on two hosts whose GPUs each fit a profile. The "
        "profile is chosen at startup, downloaded once and served."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="No profile fits",
    summary=L(
        novice=(
            "The same container is started on a server whose one graphics "
            "processor has 40 GB of memory. None of the four versions of "
            "the model in the container is expected to fit. You might "
            "expect the container to stop and say so. In the current "
            "release it does not: it prints a warning, picks the closest "
            "version, downloads all 30 GB of it and tries anyway. The "
            "attempt fails, and the service never becomes ready."
        ),
        standard=(
            "The image is started on a host with one 40 GB GPU. No "
            "profile's memory estimate fits. NIM 2.1.6 treats the estimate "
            "as advice: it warns, takes a fallback profile, downloads it "
            "and tries to start it at the full context length. The backend "
            "cannot reserve the memory, and the readiness probe never "
            "returns 200."
        ),
        expert=(
            "1 x 40 GB. No estimate fits; 2.1.6 warns, takes the fp8 tp1 "
            "fallback, downloads 30 GB, fails at load. Never ready."
        ),
    ),
    what_fails=(
        "No profile's estimate fits the GPU. The fallback needs 54 GB in a "
        "40 GB GPU, 14 GB short, so the backend stops while loading and "
        "the service never reports ready. Zero requests are served."
    ),
    what_holds=(
        "The byte ledger still closes: 30 GB of profile files, 30 "
        "downloaded once, and 0 bytes downloaded on the restart, because "
        "the cache is still on the host. The liveness probe answers "
        "throughout, so only the readiness probe tells the truth."
    ),
    basis=(
        "Documented for NIM 2.1.6: a predicted memory shortfall produces a "
        "warning and not a startup rejection, and NIM attempts to download "
        "and start the selected profile without reducing the context "
        "length; NIM_MAX_MODEL_LEN overrides that length. The 2.0.13 "
        "documentation said profiles that do not fit are excluded, so on "
        "that release nothing would be downloaded. This twin's reading: "
        "which fallback is tried, that the backend fails after the weights "
        "are in (as the open-source vLLM engine does when its context "
        "memory does not fit), that the proxy stays up, the restart, and "
        "every gigabyte and second."
    ),
    sources=[_PROFILES, _MEMORY, _ENV, _OLD],
)

SCENARIOS = [DEFAULT, SCENARIO]


_PROSE: dict[str, dict] = {
    "stopped": dict(
        label="Stopped: the same image, a host with one 40 GB GPU",
        active=["manifest"],
        cost=1,
        description=L(
            novice=(
                "This is the same container image as before, with the same "
                "list of four ways to run the model inside it. What has "
                "changed is the server. Host C has a single graphics "
                "processor with 40 GB of memory. Nothing is running yet, "
                "and the folder the container will use as its cache is "
                "empty. Keep one idea in mind as you step through: the "
                "container contains no model. It will have to decide which "
                "version to fetch after it has looked at this hardware, "
                "and this time none of the four is a comfortable fit."
            ),
            standard=(
                "The same image and the same four-profile manifest, on a "
                "third host: one GPU with 40 GB. Nothing runs and host C's "
                "cache volume is empty. The image carries no weights, so "
                "everything below depends on what the selector makes of "
                "this GPU."
            ),
            expert="Same image, host C: 1 x 40 GB. Cache empty.",
        ),
    ),
    "proxy": dict(
        label="docker run: the proxy is live, the service is not ready",
        active=["proxy"],
        cost=1,
        description=L(
            novice=(
                "The operator starts the container with the usual command. "
                "As always, the first thing up is the small front door "
                "called the proxy. Ask it whether it is alive and it says "
                "yes. Ask it whether the service is ready for work and it "
                "says no. Both answers are correct at this point on any "
                "host. Watch these two answers for the rest of the trace: "
                "the first will stay yes, and the second will never "
                "change."
            ),
            standard=(
                "docker run, as on the happy path. The proxy binds port "
                "8000 first. /v1/health/live answers 200 and "
                "/v1/health/ready does not. That is the normal state two "
                "seconds into any start. In this trace it is also the "
                "final state."
            ),
            expert="Proxy on :8000. Live 200, ready not 200.",
        ),
    ),
    "detect": dict(
        label="Detect: one GPU, 40 GB",
        active=["selector", "gpu"],
        cost=1,
        description=L(
            novice=(
                "The container looks at the hardware it was given and "
                "finds one graphics processor with 40 GB of memory. That "
                "is the only fact it needs from the server. Everything "
                "else it needs is in the list it brought with it. The "
                "table on the right now shows how each of the four "
                "versions of the model compares with this one processor."
            ),
            standard=(
                "The container reads the GPUs it was given: one, with "
                "40 GB. NIM_MODEL_PROFILE is unset, so selection is "
                "automatic. The verdict table is the selector's view of "
                "the manifest on this host."
            ),
            expert="Detected 1 x 40 GB. Automatic selection.",
        ),
    ),
    "select": dict(
        label="Select: no estimate fits, so a fallback is taken with a warning",
        active=["manifest", "selector", "gpu"],
        cost=4,
        description=L(
            novice=(
                "The selector works through the list. Two versions need "
                "two graphics processors, and there is one. One version "
                "has 60 GB of weights, which cannot go into 40 GB. The "
                "last, the compact version on one processor, has 30 GB of "
                "weights. Those fit. But a model needs working room as "
                "well as its weights, and with that room the estimate is "
                "54 GB, 14 GB more than the processor has. So nothing "
                "fits. An older release of this software would stop here "
                "and choose nothing. The current release prints a warning "
                "and chooses the compact version anyway, as a fallback. "
                "The warning is easy to miss in a long startup log, and "
                "nothing on the outside of the container shows it."
            ),
            standard=(
                "Verdicts on 1 x 40 GB: both two-GPU profiles are "
                "incompatible (one GPU), bf16 on one GPU is incompatible "
                "(60 GB of weights), and fp8 on one GPU is low memory: its "
                "30 GB of weights fit, its full estimate of 54 GB does "
                "not. No profile is compatible. In NIM 2.1.6 the estimate "
                "guides preference and does not exclude a fallback, and a "
                "predicted shortfall is a warning, not a startup "
                "rejection. The selector takes vllm-fp8-tp1-pp1. Which "
                "fallback it takes is this twin's reading. The 2.0.13 "
                "documentation said such profiles are excluded."
            ),
            expert=(
                "0 compatible. fp8 tp1 low memory (54 > 40). 2.1.6: "
                "warning, fallback vllm-fp8-tp1-pp1. 2.0.13 would exclude."
            ),
        ),
    ),
    "download": dict(
        label="Download: 30 GB fetched for a profile that will not start",
        active=["downloader", "edge", "registry", "cache"],
        cost=6,
        description=L(
            novice=(
                "Having chosen, the container does what it always does "
                "next: it downloads the files for that version, all 30 GB "
                "of them, into the cache folder on the server. On this "
                "example's network that takes four minutes. This is the "
                "part people do not expect. The container already "
                "estimated that the model would not fit, and it downloads "
                "it regardless, because in this release the estimate is "
                "advice and not a rule. The download is counted here like "
                "any other: 30 GB of files, 30 downloaded, none from the "
                "cache."
            ),
            standard=(
                "NIM attempts to download and start the selected profile, "
                "so the fallback's files are fetched: 30 GB into host C's "
                "cache, 240 s on the illustrative 1 Gb/s link. The byte "
                "ledger closes as on the happy path: 30 GB of profile "
                "files = 30 downloaded + 0 from cache. The plan for this "
                "scenario expected nothing to be downloaded. That would "
                "be the 2.0.13 behaviour; under 2.1.6 the download "
                "happens, and it is the cost of an advisory estimate."
            ),
            expert=(
                "30 GB downloaded for the fallback (240 s). Ledger "
                "30 = 30 + 0. Advisory estimate: the fetch is not gated."
            ),
        ),
    ),
    "load": dict(
        label="Load: the weights go in, the context memory does not",
        active=["cache", "backend", "gpu"],
        cost=4,
        description=L(
            novice=(
                "The program that runs the model starts up and reads the "
                "30 GB of weights from the cache into the graphics "
                "processor. That works, and leaves 10 GB free. Then it "
                "tries to set aside the working memory the model needs to "
                "handle its longest allowed conversation, 20 GB for that "
                "plus a few more for the rest. There is not enough left. "
                "The container does not quietly shorten the conversation "
                "length to make it fit. The program stops with an error. "
                "Thirty-five seconds after it started, the processor "
                "holds nothing."
            ),
            standard=(
                "The backend starts and reads 30 GB of weights into GPU "
                "memory, which fits in 40 GB. It then has to reserve the "
                "KV cache for the full context length, 20 GB, plus 2 GB "
                "of activations and 2 GB of overhead: 54 GB against 40, "
                "14 GB short. NVIDIA says NIM does not reduce the context "
                "length automatically. The backend exits after 35 s. That "
                "it fails at this point and in this way is the twin's "
                "reading, taken from how the vLLM engine behaves; NIM's "
                "documentation says only that the attempt is made."
            ),
            expert=(
                "Weights 30 GB in; KV cache 20 + 2 + 2 does not fit "
                "(54 > 40). No automatic context reduction. Backend exits."
            ),
        ),
    ),
    "failed": dict(
        label="Never ready: live answers 200, ready does not",
        active=["proxy"],
        cost=3,
        description=L(
            novice=(
                "This is what the failure looks like from outside. The "
                "front door is still open. Ask it whether it is alive and "
                "it still says yes. Ask it whether the service is ready "
                "and it still says no, exactly as it did two seconds "
                "after the start. No request has been answered and none "
                "will be. Anyone watching only the first question would "
                "think the service was healthy. The second question is "
                "the one that tells the truth, which is why systems that "
                "send traffic to a service are meant to ask that one. The "
                "30 GB that was downloaded is still in the cache."
            ),
            standard=(
                "The proxy is up, the backend is not. /v1/health/live "
                "still answers 200; /v1/health/ready has not returned 200 "
                "on any step, and requests served is 0. A liveness probe "
                "alone would report this container healthy. The cache "
                "holds 30 GB and the GPU holds no weights. The documented "
                "ways out are a host whose GPUs fit a profile, or "
                "NIM_MAX_MODEL_LEN to shorten the context so the fallback "
                "fits; neither is applied here. That the proxy survives "
                "its backend is the twin's reading."
            ),
            expert=(
                "Live 200, ready never 200, 0 served. Cache 30 GB, GPU "
                "empty. Fix: larger GPU or NIM_MAX_MODEL_LEN."
            ),
        ),
    ),
    "restart": dict(
        label="Restart: nothing downloaded, and the same failure",
        active=["proxy", "manifest", "selector", "gpu", "cache", "backend"],
        cost=3,
        description=L(
            novice=(
                "Someone, or an automatic supervisor, replaces the "
                "container with a fresh one, hoping it will come up this "
                "time. One thing goes right. The new container finds the "
                "30 GB already in the cache folder on the server, so it "
                "downloads nothing. The counter for bytes downloaded on "
                "restart reads zero, just as on the happy path. "
                "Everything else repeats. The hardware has not changed, "
                "so the same version is chosen with the same warning, the "
                "same weights go in, the same working memory does not "
                "fit, and the service is still not ready. Restarting does "
                "not fix a model that is too big for its processor."
            ),
            standard=(
                "The container is replaced. Selection runs again on the "
                "same GPU and takes the same fallback. Its 30 GB are in "
                "host C's cache, so bytes downloaded on restart is 0: the "
                "ledger for this start is 30 GB of files = 0 downloaded + "
                "30 from cache. The backend fails at the same reservation "
                "after another 35 s. Two starts, two backend failures, "
                "0 requests served, and the readiness probe has never "
                "returned 200. The cache did its job; a restart loop "
                "costs time here and no bandwidth."
            ),
            expert=(
                "Restart: same fallback, 0 bytes fetched (30 from cache), "
                "same failure. 2 starts, 0 served, never ready."
            ),
        ),
    ),
}


def run_no_fit(
    host: dict = HOST_C, persistent_cache: bool = True
) -> list[NoFitState]:
    """The trace. ``host`` and ``persistent_cache`` exist so the tests can
    show that the failure and the zero on restart are both computed: a host
    that fits a profile does not fail, and a cache inside the container is
    fetched again."""
    cache: dict[str, int] = {}
    downloaded_total = 0
    states: list[NoFitState] = []

    profile: tuple[str, int] | None = None
    fallback = False
    selected = ""
    seen = False
    files = downloaded = from_cache = 0
    in_gpu = 0
    proxy_up = backend_up = ready = False
    on_restart_gb = 0
    failures = 0
    clock = 0.0
    container_starts = 0
    past_download = False

    def attempt_load() -> None:
        """Start the backend with the selected profile's files."""
        nonlocal backend_up, in_gpu, ready, failures, clock
        clock += weights_load_seconds(files)
        if backend_starts(profile, host):
            backend_up, in_gpu, ready = True, files, True
        else:
            backend_up, in_gpu, ready = False, 0, False
            failures += 1

    for i, phase in enumerate(PHASE_ORDER):
        prose = _PROSE[phase]
        if phase == "proxy":
            container_starts += 1
            proxy_up = True
            clock += PROXY_SECONDS
        elif phase == "detect":
            seen = True
            clock += DETECT_SECONDS
        elif phase == "select":
            profile, fallback = chosen_profile(host)
            if profile is None:
                raise ValueError(f"nothing is eligible on {host['name']}")
            selected = describe(*profile)
            files = profile_files_gb(profile)
            clock += SELECT_SECONDS
        elif phase == "download":
            downloaded = download_needed_gb(profile, cache)
            from_cache = files - downloaded
            cache[selected] = cache.get(selected, 0) + downloaded
            downloaded_total += downloaded
            past_download = True
            clock += download_seconds(downloaded)
        elif phase == "load":
            attempt_load()
        elif phase == "restart":
            if not persistent_cache:
                cache.clear()  # the cache was inside the container
            container_starts += 1
            profile, fallback = chosen_profile(host)
            selected = describe(*profile)
            files = profile_files_gb(profile)
            downloaded = download_needed_gb(profile, cache)
            from_cache = files - downloaded
            cache[selected] = cache.get(selected, 0) + downloaded
            downloaded_total += downloaded
            on_restart_gb += downloaded
            clock += (
                PROXY_SECONDS + DETECT_SECONDS + SELECT_SECONDS
                + download_seconds(downloaded)
            )
            attempt_load()

        shown = verdicts(host) if seen else []
        states.append(
            NoFitState(
                step=i,
                phase=phase,
                label=prose["label"],
                description=prose["description"],
                active_regions=prose["active"],
                application_code_changes=0,
                bytes_downloaded_on_restart=on_restart_gb * GB,
                host=host["name"],
                gpu_count=host["gpu_count"] if seen else 0,
                gpu_memory_gb_each=host["gpu_memory_gb"] if seen else 0,
                container_starts=container_starts,
                profiles=[
                    v.model_copy(update={"selected": bool(selected) and v.description == selected})
                    for v in shown
                ],
                profiles_in_manifest=len(MANIFEST),
                profiles_compatible=sum(1 for v in shown if v.fit == "compatible"),
                selected_profile=selected,
                profile_files_gb=files,
                downloaded_this_start_gb=downloaded if past_download else 0,
                served_from_cache_gb=from_cache if past_download else 0,
                cache_gb=sum(cache.values()),
                downloaded_total_gb=downloaded_total,
                weights_in_gpu_memory_gb=in_gpu,
                proxy_up=proxy_up,
                backend_up=backend_up,
                live=proxy_up,
                ready=ready,
                requests_served=0,
                seconds_to_ready=0,
                clock_seconds=clock,
                cycle_cost=prose["cost"],
                fallback_used=fallback,
                estimated_gb_needed=per_gpu_estimate_gb(profile) if profile else 0,
                memory_shortfall_gb=shortfall_gb(profile, host) if profile else 0,
                backend_failures=failures,
            )
        )
    return states


def simulate_no_fit() -> list[NoFitState]:
    """The failure trace as pure data: host C, a mounted cache."""
    return run_no_fit()


def fit_class(profile: tuple[str, int], host: dict) -> str:
    """The selector's verdict on one profile (``engine.classify``)."""
    return classify(*profile, host)
