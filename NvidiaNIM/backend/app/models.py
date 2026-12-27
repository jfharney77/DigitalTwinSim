"""Data models for the NVIDIA NIM digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, applicationCodeChanges,
bytesDownloadedOnRestart, ...), so the React frontend can consume responses
directly.

Alias gotcha (see CLAUDE.md): the camelCase generator mangles names with
embedded digits or acronyms, so quantities are spelled in words
(``gpu_memory_gb_each`` -> ``gpuMemoryGbEach``) and every key was checked by
hand against ``frontend/src/types.ts``. The two hero counters carry explicit
aliases anyway, so a change to the generator cannot silently rename them.

The subject is one *container start*, not a power-on of hardware: an
operator runs a NIM image on a host, the container looks at the GPUs it was
given, selects a model profile from the manifest it shipped with, downloads
that profile's files into a cache, launches the inference backend and
reports ready. Then it is restarted, and then the same image is started on
different hardware. Two counters exist to be zero:
``bytesDownloadedOnRestart`` and ``applicationCodeChanges``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "client",      # the application: it knows a URL and a model name
    "proxy",       # the thin proxy on the external port: the API surface
    "manifest",    # the model manifest baked into the image: the profiles
    "selector",    # profile selection: reads the manifest and the GPUs
    "downloader",  # model download: fetches one profile's files, checks sums
    "backend",     # the inference backend (vLLM), on a loopback port
    "gpu",         # the GPUs the container was given
    "cache",       # the model cache: a host volume mounted into the container
    "edge",        # the network edge of the host
    "registry",    # the model source (NGC), reached only to download
]

# Where a region lives. The renderer outlines the container and the host
# from this field, so "the cache is not inside the container" is data.
Zone = Literal["client", "api", "container", "host", "edge", "outside"]

# One image's life in this trace, in order. Phases never regress.
StartupPhase = Literal[
    "stopped",    # the image is pulled, the cache is empty, nothing runs
    "proxy",      # docker run: the proxy listens, the service is not ready
    "detect",     # the container reads the GPUs it was given
    "select",     # the profile is chosen from the manifest
    "download",   # that profile's files are fetched into the cache
    "load",       # the backend starts and the weights go into GPU memory
    "ready",      # the readiness probe answers 200
    "request",    # the first chat completion
    "restart",    # the container is replaced; the cache is still there
    "rehost",     # the same image is started on different hardware
    "unchanged",  # the same request is sent to the second host
]

Fit = Literal["compatible", "low-memory", "incompatible"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class StackAnatomy(CamelModel):
    """The application, the container, the host under it and the registry
    beyond the network edge, annotated. ``width``/``height`` set the
    viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StackRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ProfileVerdict(CamelModel):
    """One manifest profile as the selector saw it on one host."""

    description: str
    precision: str
    tensor_parallel: int
    weights_gb: int
    # Estimated GPU memory per GPU: weights, KV cache, activations, overhead.
    estimated_gb_per_gpu: float
    fit: Fit
    selected: bool = False
    # The longest context one sequence can have in the memory left after
    # weights, activations and overhead, in whole 16-token cache blocks, and
    # how many full-context sequences fit at once. The twin's arithmetic
    # from an illustrative model shape; 0 when the weights do not fit.
    max_context_tokens: int = Field(default=0, ge=0)
    concurrent_at_full_context: int = Field(default=0, ge=0)


class StartupState(CamelModel):
    """One moment of the container's life; pure data the renderer consumes."""

    step: int
    phase: StartupPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # Hero counter one: differences between the request the application
    # sends to the first host and the one it sends to the second. Computed
    # by diffing the two requests field by field; zero on every step.
    application_code_changes: int = camel("applicationCodeChanges", ge=0)
    # Hero counter two: bytes fetched from the registry by a start that
    # found its profile already in the cache. Computed as the profile's
    # files minus what the cache holds; zero on every step.
    bytes_downloaded_on_restart: int = camel("bytesDownloadedOnRestart", ge=0)
    # Which host this step happens on, and what the container can see there.
    host: str
    gpu_count: int = Field(ge=0)
    gpu_memory_gb_each: int = Field(ge=0)
    # How many times a container has been started so far, across hosts.
    container_starts: int = Field(ge=0)
    # The selector's view at this step. Empty until the GPUs are detected.
    profiles: list[ProfileVerdict] = Field(default_factory=list)
    profiles_in_manifest: int = Field(ge=0)
    profiles_compatible: int = Field(ge=0)
    # The profile this start chose; "" until selection has run.
    selected_profile: str = ""
    # The byte ledger of the current start, in whole gigabytes. Once the
    # download stage has passed, downloaded + from cache == profile files.
    profile_files_gb: int = Field(ge=0)
    downloaded_this_start_gb: int = Field(ge=0)
    served_from_cache_gb: int = Field(ge=0)
    # What this host's cache volume holds, and everything ever downloaded
    # to it. With no eviction they are equal.
    cache_gb: int = Field(ge=0)
    downloaded_total_gb: int = Field(ge=0)
    # Weights resident in GPU memory on this host.
    weights_in_gpu_memory_gb: int = Field(ge=0)
    # The two probes and the two processes.
    proxy_up: bool = False
    backend_up: bool = False
    live: bool = False
    ready: bool = False
    # Requests answered so far, and the request sent at this step, if any.
    requests_served: int = Field(ge=0)
    request_path: str = ""
    request_model: str = ""
    # Seconds from ``docker run`` to ready for the current start (0 until
    # it is ready), and a running clock over the whole trace. Illustrative.
    # (Not named ``elapsed_seconds``: the clock holds still on the steps
    # where nothing is started, and the shared trace check reserves that
    # name for a clock that always advances.)
    seconds_to_ready: float = Field(ge=0)
    clock_seconds: float = Field(ge=0)
    # UI dwell ticks; the first download gets the most.
    cycle_cost: int = 1
    # One more sentence for the step, kept apart from ``description`` so
    # that text is unchanged: on the ready step, how many conversations of
    # the reference length the selected profile holds. "" elsewhere.
    context_note: str = ""


class StartSummary(CamelModel):
    """One container start, for the ledger."""

    host: str
    gpus: str
    selected_profile: str
    profile_files_gb: int
    downloaded_gb: int
    served_from_cache_gb: int
    seconds_to_ready: float
    # Conversations of 8,192 tokens the selected profile holds at once.
    concurrent_at_8k: int = camel("concurrentAt8k", default=0, ge=0)


class Ledger(CamelModel):
    """The two claims as arithmetic over the trace. Illustrative sizes and
    timings; the comparison itself is computed."""

    starts: list[StartSummary]
    # The request the application sends, on each host.
    request_on_first_host: dict
    request_on_second_host: dict
    fields_compared: int
    application_code_changes: int = camel("applicationCodeChanges", ge=0)
    profiles_chosen: list[str]
    bytes_downloaded_on_restart: int = camel("bytesDownloadedOnRestart", ge=0)
    # What the same restart fetches when the cache is not a mounted volume.
    bytes_downloaded_on_restart_without_volume: int


class ContextFitRow(CamelModel):
    """One profile on one host, as the context arithmetic sees it."""

    host: str
    gpus: str
    profile: str
    fit: Fit
    selected: bool = False
    # Memory left for the KV cache, summed over the profile's GPUs.
    kv_free_gb: float = Field(ge=0)
    max_context_tokens: int = Field(ge=0)
    concurrent_at_full_context: int = Field(ge=0)
    concurrent_at_8k: int = camel("concurrentAt8k", ge=0)


class ContextFit(CamelModel):
    """The Explain entry for the context arithmetic: the formula, the
    numbers it multiplies, and what the twin does not model. Every number
    the page shows about context length is read from here or from the
    profile verdicts, never from a frontend constant."""

    title: str
    # Said beside the numbers wherever they are drawn.
    shape_label: str
    formula: str
    worked: str
    # The three numbers of the shape, then what they are multiplied by.
    layers: int
    kv_heads: int
    head_dim: int
    vectors_per_head: int
    kv_dtype: str
    bytes_per_kv_element: int
    kv_bytes_per_token: int
    # The full context, the cache it needs, and the block the cache is
    # allocated in.
    max_model_len: int
    full_context_kv_bytes: int
    full_context_kv_gb: int
    kv_block_tokens: int
    bytes_per_block: int
    reference_context_tokens: int
    explanation: str
    block_basis: str
    not_modelled: str
    rows: list[ContextFitRow] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)


class StartupResponse(CamelModel):
    trace: list[StartupState]
    # The Explain entry for the context arithmetic (optional, additive).
    context_fit: ContextFit | None = None
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    ledger: Ledger
    intro_title: str = ""
    intro: str = ""


# --- the failure scenario (future_enhancements/51) ---------------------------

# Phases of the ``no-profile-fits`` trace, in order: one image started on a
# host where no profile's memory estimate fits.
NoFitPhase = Literal[
    "stopped",   # the image is pulled, the cache is empty, nothing runs
    "proxy",     # docker run: the proxy listens, the service is not ready
    "detect",    # the container reads the one GPU it was given
    "select",    # no estimate fits; the selector warns and takes a fallback
    "download",  # the fallback's files are fetched anyway
    "load",      # the weights go in; the context memory does not fit
    "failed",    # the backend is gone; live answers, ready never does
    "restart",   # the container is replaced: nothing downloaded, same end
]


class NoFitState(StartupState):
    """One step of the failure trace: the same counters as ``StartupState``
    plus what the fallback start ran out of."""

    phase: NoFitPhase  # type: ignore[assignment]
    # True once the selector has taken a profile whose estimate does not fit.
    fallback_used: bool = False
    # The selected profile's full estimate per GPU, and how far it is over
    # the GPU's memory. 0 until a profile is selected.
    estimated_gb_needed: float = Field(default=0, ge=0)
    memory_shortfall_gb: float = Field(default=0, ge=0)
    # Times the backend has tried to start and stopped.
    backend_failures: int = Field(default=0, ge=0)


class ScenarioInfo(CamelModel):
    """One trace this twin can play, as ``GET /api/scenarios`` lists it."""

    id: str
    name: str
    summary: str
    # What fails, and what must still hold while it does.
    what_fails: str = ""
    what_holds: str = ""
    # What is documented behaviour and what is this twin's reading.
    basis: str = ""
    sources: list[SourceLink] = Field(default_factory=list)


class NoFitResponse(CamelModel):
    """``GET /api/startup?scenario=no-profile-fits``. No ledger of
    completed starts is served, because no start completes."""

    scenario: ScenarioInfo
    trace: list[NoFitState]
    context_fit: ContextFit | None = None
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


# --- the failure scenario probe-too-short (TI-074) --------------------------

ProbePhase = Literal[
    "stopped",  # the probe is set, nothing runs
    "select",   # attempt 1: live, not ready, the probe counting
    "killed",   # the budget ran out and the container was killed
    "ready",    # an attempt answered readiness inside the budget
    "stuck",    # every later attempt is this one again
]

CacheMode = Literal["container", "volume-resume", "volume-restart"]


class ProbeState(StartupState):
    """One step of the probe trace. The gigabyte fields are floats here: a
    download cut off by the probe stops part way through a gigabyte."""

    phase: ProbePhase  # type: ignore[assignment]
    downloaded_this_start_gb: float = Field(ge=0)  # type: ignore[assignment]
    served_from_cache_gb: float = Field(ge=0)  # type: ignore[assignment]
    cache_gb: float = Field(ge=0)  # type: ignore[assignment]
    downloaded_total_gb: float = Field(ge=0)  # type: ignore[assignment]
    attempt: int = Field(ge=0)
    attempt_seconds: float = Field(ge=0)
    # Profile files still not fetched when the attempt ended.
    missing_gb: float = Field(ge=0)
    probe_killed: bool = False
    failure_threshold: int = Field(ge=1)
    period_seconds: int = Field(ge=1)
    budget_seconds: int = Field(ge=1)


class ProbeAttempt(CamelModel):
    number: int
    downloaded_gb: float
    from_cache_gb: float
    seconds: float
    ready: bool


class ProbeHost(CamelModel):
    host: str
    profile: str
    cold_seconds: float
    warm_seconds: float
    # ceil(seconds / periodSeconds), from an empty and from a full cache.
    minimum_threshold: int
    minimum_threshold_warm: int
    # 0 when no attempt ever becomes ready.
    ready_on_attempt: int = Field(ge=0)
    # Every attempt up to readiness, or to the first one that repeats.
    attempts: list[ProbeAttempt]


class ProbeOption(CamelModel):
    id: CacheMode
    label: str


class ProbeDefault(CamelModel):
    """A published startup probe default. ``budget_seconds`` is period times
    threshold, without the initial delay."""

    source: str
    initial_delay_seconds: int | None
    period_seconds: int
    failure_threshold: int
    budget_seconds: int


class ProbeReadout(CamelModel):
    failure_threshold: int
    period_seconds: int
    budget_seconds: int
    cache: CacheMode
    scenario_failure_threshold: int
    max_failure_threshold: int
    cache_options: list[ProbeOption]
    hosts: list[ProbeHost]
    defaults: list[ProbeDefault]


class ProbeRequest(CamelModel):
    """``POST /api/probe``. Unknown keys are refused."""

    model_config = ConfigDict(extra="forbid")

    failure_threshold: int = Field(default=30, ge=1, le=120)
    cache: CacheMode = "container"
    level: int = Field(default=3, ge=1, le=5)


class ProbeResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[ProbeState]
    probe: ProbeReadout
    context_fit: ContextFit | None = None
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


class FleetPath(CamelModel):
    """The last host of a fleet, by one way of getting the files (DCI-264)."""

    download_s: float = Field(ge=0)
    ready_s: float = Field(ge=0)
    # What the registry sends to the whole site.
    registry_gb: float = Field(ge=0)


class FleetRow(CamelModel):
    hosts: int = Field(ge=1)
    direct: FleetPath
    shared_cache: FleetPath


class FleetResponse(CamelModel):
    profile: str
    profile_gb: float
    host_link_gbps: float
    host_link_choices: list[float]
    uplink_gbps: float
    cache_gbps: float
    registry_client_gbps: float | None
    fixed_s: float
    load_s: float
    # None when the shared cache never wins in the range searched.
    crossover_hosts: int | None
    selected: FleetRow
    rows: list[FleetRow]
    # Every fleet size the slider offers, so moving it asks for nothing.
    sweep: list[FleetRow]
    explanation: str
    caution: str
    basis: str
