"""Data models for the NVIDIA Dynamo-Triton digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, requestsDropped,
maxQueueDelayExceeded, gpuBusyUs, regionIds, ...), so the React frontend can
consume responses directly. Field names were chosen to camelize
unambiguously (see CLAUDE.md's alias gotcha): times end in ``_us``
(microseconds) and there are no digits or acronyms in the middle.

The subject is software: NVIDIA Dynamo-Triton, formerly NVIDIA Triton
Inference Server, an open-source server that puts trained models behind an
HTTP or gRPC endpoint. The story is one scheduling decision. Requests for
one model arrive one at a time; the dynamic batcher may hold a request for
up to a configured delay so that several can be executed as one batch. The
trace serves one fixed arrival sequence two ways, with batching and
without, and keeps a ledger of both. ``requests_dropped`` and
``max_queue_delay_exceeded`` are the fields the twin exists for, and both
exist to be 0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "client",      # the applications sending inference requests
    "frontend",    # Triton's HTTP/REST and gRPC endpoints
    "queue",       # the model's scheduler queue: where a request waits
    "batcher",     # the dynamic batcher: decides when a batch leaves
    "instance",    # one execution instance of the model, on a backend
    "gpu",         # the GPU both configurations run on
    "baseline",    # the same model with batching off, for comparison
    "config",      # the model repository and its config.pbtxt
    "metrics",     # the metrics endpoint: the counters the ledger reads
]

# Phases, in order: one arrival sequence, served two ways.
BatchPhase = Literal[
    "idle",     # server up, nothing sent
    "load",     # the model and its configuration are loaded
    "lone",     # four requests far apart: the delay is pure cost
    "stream",   # one request a millisecond: batches form
    "backlog",  # the unbatched copy works through what it could not keep up with
    "burst",    # sixteen at once: a full batch leaves with no wait
    "drain",    # the batched copy is finished; the unbatched one is not
    "done",     # both ledgers closed
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PipelineRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class PipelineAnatomy(CamelModel):
    """The request-path map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PipelineRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class BatchState(CamelModel):
    """One step of the trace: both configurations, read at the same instant."""

    step: int
    phase: BatchPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Requests sent so far. The same arrival sequence feeds both copies.
    arrived: int = Field(ge=0)

    # --- dynamic batching ---------------------------------------------------
    # Answered, on the GPU right now, and waiting in the scheduler queue.
    # arrived = served + executing + queued + requests_dropped, every step.
    served: int = Field(ge=0)
    executing: int = Field(ge=0)
    queued: int = Field(ge=0)
    # Hero counter: arrived requests that are in none of those three places.
    # It exists to be 0.
    requests_dropped: int = Field(ge=0, le=0)
    # Hero counter: requests the batcher held, with the instance free, for
    # longer than the configured delay. It exists to be 0.
    max_queue_delay_exceeded: int = Field(ge=0, le=0)
    # Executions started, and the size of the one on the GPU now (0 if idle).
    batches_run: int = Field(ge=0)
    batch_on_gpu: int = Field(ge=0)
    # Microseconds the instance has spent executing so far.
    gpu_busy_us: int = Field(ge=0)
    # Longest so far: arrival to answer, arrival to dispatch, and the part
    # of the queue wait that was the batcher holding with the instance free.
    max_latency_us: int = Field(ge=0)
    max_queue_wait_us: int = Field(ge=0)
    max_batcher_hold_us: int = Field(ge=0)

    # --- the same model with batching off ----------------------------------
    single_served: int = Field(ge=0)
    single_executing: int = Field(ge=0, le=1)
    single_queued: int = Field(ge=0)
    single_requests_dropped: int = Field(ge=0, le=0)
    single_gpu_busy_us: int = Field(ge=0)
    single_max_latency_us: int = Field(ge=0)

    # Illustrative microseconds since the trace began, and the same instant
    # in milliseconds.
    elapsed_us: int
    elapsed_ms: float
    # UI dwell ticks; the long stage (a lone request held for the full
    # delay) gets the most.
    cycle_cost: int = 1


class ModelSettings(CamelModel):
    """The model configuration the trace runs, served so the UI can show
    the arithmetic the trace is computed from."""

    max_batch_size: int
    max_queue_delay_us: int
    instance_count: int
    exec_base_us: int
    exec_per_item_us: int
    lone_requests: int
    stream_requests: int
    stream_spacing_us: int
    burst_requests: int
    total_requests: int


class BatchRecord(CamelModel):
    """One execution of the dynamic-batching run."""

    id: int
    dispatch_us: int
    size: int
    exec_us: int
    # How long the oldest request in the batch had been queued at dispatch.
    oldest_wait_us: int
    # Why the batch left when it did: "delay", "full" or "instance-free",
    # or "shape" in a run with mixed input shapes (the next request differed).
    reason: str


class ComparisonRow(CamelModel):
    """One configuration's totals over the whole arrival sequence."""

    id: str
    name: str
    setting: str
    served: int
    dropped: int
    executions: int
    gpu_busy_us: int
    lone_latency_us: int
    stream_max_latency_us: int
    burst_max_latency_us: int
    stream_throughput_per_s: float
    max_batcher_hold_us: int
    max_queue_wait_us: int


class BatchResponse(CamelModel):
    trace: list[BatchState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    settings: ModelSettings
    batches: list[BatchRecord]
    # The same arrivals with batching off, one execution per request
    # (DCI-281: the executions strip draws both lanes).
    single_batches: list[BatchRecord] = []
    comparison: list[ComparisonRow]
    # The model configuration the trace runs, as text.
    config_text: str
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# --- the failure scenario (future_enhancements/51) ---------------------------

# Phases of the ``queue-overflows`` trace, in order: a bounded queue under
# more traffic than the model can serve.
OverflowPhase = Literal[
    "armed",     # the model is loaded with a queue limit; nothing sent
    "surge",     # requests arrive faster than the instance can serve them
    "filling",   # the queue grows toward its limit; none refused yet
    "overflow",  # the queue is full: the first request is rejected
    "shedding",  # every arrival that finds the queue full is rejected
    "drain",     # arrivals stop; what was admitted is still served
    "closed",    # both ledgers closed, the rejected counted in each
]


class OverflowState(BatchState):
    """One step of the failure trace. The same ledger as ``BatchState``,
    with the two fields that exist to be 0 on the happy path allowed to
    count: here a rejected request is a row, not an absence."""

    phase: OverflowPhase  # type: ignore[assignment]
    requests_dropped: int = Field(ge=0)
    single_requests_dropped: int = Field(ge=0)
    # ``ModelQueuePolicy.max_queue_size`` for this trace.
    queue_limit: int = Field(ge=1)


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


class OverflowResponse(BatchResponse):
    """``GET /api/batch?scenario=queue-overflows``: the same shape as the
    happy path, with the scenario's own states and its description."""

    trace: list[OverflowState]  # type: ignore[assignment]
    scenario: ScenarioInfo


# --- the lab inputs (future_enhancements/27) ---------------------------------


class Scenario(CamelModel):
    """What a learner sets: the model configuration and the arrivals.

    The defaults are the happy path's own values, so ``Scenario()`` is the
    configuration and the arrival sequence ``GET /api/batch`` plays. A
    ``max_queue_size`` of 0 means no limit, which is Triton's default.
    """

    max_batch_size: int = Field(8, ge=1, le=32)
    max_queue_delay_us: int = Field(2_000, ge=0, le=20_000)
    max_queue_size: int = Field(0, ge=0, le=256)
    lone_requests: int = Field(4, ge=0, le=4)
    stream_requests: int = Field(48, ge=0, le=256)
    stream_spacing_us: int = Field(1_000, ge=250, le=20_000)
    burst_requests: int = Field(16, ge=0, le=64)


class RunState(BatchState):
    """One step of a learner's run. The same ledger as ``BatchState``; a
    queue limit can reject, so the two counters that exist to be 0 on the
    happy path are allowed to count here."""

    requests_dropped: int = Field(ge=0)
    max_queue_delay_exceeded: int = Field(ge=0)
    single_requests_dropped: int = Field(ge=0)
    # ``ModelQueuePolicy.max_queue_size`` when the scenario sets one.
    queue_limit: int | None = None


class RunSummary(CamelModel):
    """The configured (batched) run's totals, read off the request records.
    The labs grade these and the trace's last step, nothing else."""

    arrived: int
    served: int
    rejected: int
    executions: int
    gpu_busy_us: int
    # Slowest answer per part of the arrival sequence; 0 if the part is empty.
    lone_latency_us: int
    stream_max_latency_us: int
    burst_max_latency_us: int
    max_latency_us: int
    max_batcher_hold_us: int
    held_past_delay: int
    # Requests a second the stream was sent at, and was answered at.
    stream_arrival_per_s: float
    stream_throughput_per_s: float
    # When the configured copy sent its last answer, in microseconds.
    end_us: int


class RunResponse(BatchResponse):
    """``POST /api/batch``: a learner's scenario run through the same
    scheduler, in the same shape as the default trace."""

    trace: list[RunState]  # type: ignore[assignment]
    inputs: Scenario
    summary: RunSummary


class Explain(CamelModel):
    """One equation the labs test, with the prose that explains it."""

    id: str
    title: str
    equation: str
    explanation: str


class FrontierPoint(CamelModel):
    """One (arrival rate, delay) cell of the batch-delay sweep
    (``app/frontier.py``). Times are whole microseconds; GPU time per
    request is total GPU time divided by requests answered."""

    rate_per_s: float
    delay_us: int
    requests: int
    executions: int
    gpu_us: int
    gpu_us_per_request: float
    mean_batch: float
    p50_us: int
    p99_us: int
    throughput_per_s: float


class FrontierPick(CamelModel):
    """One step of ``recommend`` as a lookup table: for this rate, a p99
    target of at least ``from_p99_us`` selects ``delay_us``, until the next
    row for the same rate takes over. The saving and the latency cost are
    measured against delay 0 at the same rate."""

    rate_per_s: float
    from_p99_us: int
    delay_us: int
    gpu_us_per_request: float
    p99_us: int
    gpu_saving_pct: float
    p99_cost_us: int


class FrontierArrivalModel(CamelModel):
    """The sweep under one arrival model."""

    id: str
    name: str
    description: str
    seed: int | None = None
    points: list[FrontierPoint]
    picks: list[FrontierPick]


class FrontierResponse(CamelModel):
    """``GET /api/frontier``: the sweep, the lookup table for the
    recommendation, and the prose that says what the model is."""

    title: str
    intro: str
    explain: Explain
    cost_note: str
    limits: list[str]
    instance_count: int
    max_batch: int
    exec_base_us: int
    exec_per_item_us: int
    rates: list[float]
    delays: list[int]
    requests_per_run: int
    warmup: int
    default_rate_per_s: float
    default_p99_target_ms: float
    models: list[FrontierArrivalModel]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to inference serving; spell
    # out jargon (batch, backend, instance group, ensemble ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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
    narrative: list[str]  # paragraphs
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


# --- In-flight batching for a model that generates (DCI-119, app/generate.py) --


class GenerateConfig(CamelModel):
    """The step-time model's inputs. Bandwidth is NVIDIA's H100 SXM figure;
    the rest is illustrative."""

    weight_bytes: int
    kv_bytes_per_token: int
    hbm_bytes_per_s: int
    prompt_tokens: int
    reply_min: int
    reply_max: int
    max_tokens: int
    short_reply: int
    # One decode step at mid-reply (512 + 264 tokens of context each).
    step_ms_8: float
    step_ms_32: float
    # Run to completion's occupancy, closed form E[L] / E[max of B].
    expected_occupancy_8: float
    expected_occupancy_32: float
    saturated_requests: int
    open_loop_requests: int
    kv_tokens: int
    kv_batch: int
    kv_load: float


class GenerateRun(CamelModel):
    """One scheduler over one seeded request set. Times in seconds."""

    batching_strategy: str
    triton_max_batch_size: int
    # Fraction of run to completion's saturated capacity; 1.0 = saturated.
    load: float
    requests: int
    tokens: int
    tokens_served: int
    # Hero counter carried over: requests never finished. Zero.
    requests_dropped: int
    occupancy: float
    tokens_per_s: float
    mean_s: float
    p99_s: float
    mean_short_s: float
    mean_long_s: float
    mean_ttft_s: float


class KvRun(CamelModel):
    """In flight with a bounded KV cache, under one batch_scheduler_policy."""

    batch_scheduler_policy: str
    max_tokens_in_paged_kv_cache: int
    run: GenerateRun
    mean_cache_tokens: int
    peak_cache_tokens: int
    mean_live_sequences: float
    pauses: int
    # Context a paused sequence must rebuild on resume. Its time is not
    # modelled (prefill is not), which flatters max_utilization.
    recomputed_tokens: int


class SlotSegment(CamelModel):
    start: int
    steps: int
    # The request in the slot; -1 is an empty slot.
    request: int


class SlotStrip(CamelModel):
    """The first decode steps of the saturated batch-8 run: one row per slot."""

    batching_strategy: str
    triton_max_batch_size: int
    steps: int
    rows: list[list[SlotSegment]]
    empty_cells: int


class GenerateResponse(CamelModel):
    note: str
    config: GenerateConfig
    saturated: list[GenerateRun]
    open_loop: list[GenerateRun]
    kv: list[KvRun]
    strips: list[SlotStrip]


# --- inputs of different shapes (app/shapes.py) --------------------------------


class ShapeBatch(CamelModel):
    """One execution: the input lengths, in tokens, of the requests in it."""

    lengths: list[int]
    reason: str


class ShapeRow(CamelModel):
    """One traffic mix over the trace's own arrivals."""

    id: str
    name: str
    description: str
    # The length every input is padded to, or None where nothing is padded.
    padded_length: int | None = None
    padding_factor: float
    requests_served: int
    # Hero counter carried over: requests in none of the ledger's places.
    requests_dropped: int = Field(ge=0, le=0)
    executions: int
    mean_batch: float
    gpu_us: int
    p99_us: int
    batches: list[ShapeBatch]


class Remedy(CamelModel):
    name: str
    text: str


class ShapesResponse(CamelModel):
    """``GET /api/shapes``: the four mixes, the rule, and what to do."""

    title: str
    intro: str
    rule: str
    remedies: list[Remedy]
    cost_note: str
    # The input lengths the mixes draw from, in tokens, shortest first.
    shape_lengths: list[int]
    rows: list[ShapeRow]


# --- prefill beside in-flight decode (DCI-303, app/prefill.py) ------------------


class PrefillConfig(CamelModel):
    """The roofline's inputs. ``hbm_bytes_per_s``, ``listed_flops`` (BFLOAT16
    "with sparsity") and ``nvlink_bytes_per_s`` are NVIDIA's H100 SXM figures;
    everything else is an estimate, ``dense_flops`` and ``mfu`` above all."""

    params: int
    flop_per_param: int
    listed_flops: float
    dense_flops: float
    mfu: float
    layers: int
    d_model: int
    batch: int
    mean_reply: float
    kv_bytes_per_token: int
    hbm_bytes_per_s: int
    kv_link_bytes_per_s: float
    nvlink_bytes_per_s: float
    # The longest prompt whose steady-state chunk hides under the memory
    # time at full decode load, and the same with the memory time wrongly
    # held at its 512-token value.
    hidden_limit_tokens: float
    hidden_limit_frozen_tokens: float
    sim_requests: int
    sim_load: float


class PrefillRow(CamelModel):
    """One prompt length at full decode load, closed form. Estimates."""

    prompt_tokens: int
    need_tokens_per_step: float
    free_tokens_per_step: float
    memory_ms: float
    chunked_step_ms: float
    # The other bound: memory time plus compute time, no overlap.
    additive_step_ms: float
    compute_bound: bool
    chunked_requests_per_s: float
    # A step that carries one whole prompt: what every decoding user waits.
    whole_step_ms: float
    # The split pool's decode step: the memory time unless decode alone is
    # compute-bound.
    split_step_ms: float
    split_prefill_ms: float
    prefill_gpus_per_decode_gpu: float
    split_requests_per_s_per_gpu: float
    kv_bytes: int
    kv_link_ms: float
    kv_nvlink_ms: float


class PrefillSensitivity(CamelModel):
    """How far the answer moves with the one compute estimate."""

    mfu: float
    free_tokens_at_512: float = camel("freeTokensAt512")
    hidden_limit_tokens: float
    chunked_step_ms_at_4096: float = camel("chunkedStepMsAt4096")
    chunked_requests_per_s_at_4096: float = camel("chunkedRequestsPerSAt4096")
    split_requests_per_s_per_gpu_at_4096: float = camel("splitRequestsPerSPerGpuAt4096")


class PrefillRun(CamelModel):
    """One seeded event simulation beside the closed form it checks.
    ``load`` 1.0 is saturated; time-to-first-token fields are None there."""

    mode: str
    prompt_tokens: int
    load: float
    requests: int
    decode_gpus: int
    prefill_gpus: int
    # Mean prompt tokens a step, and the fixed budget (None: what fits under
    # the step's memory time, or the steady-state need if that is larger).
    chunk_tokens: float
    chunk_budget: int | None = None
    mean_live_sequences: float
    requests_per_s_per_gpu: float
    closed_requests_per_s_per_gpu: float
    # Saturated: requests served a second per GPU. Below that: the arrival
    # rate the seed drew, beside the nominal one.
    tpot_ms: float
    p99_gap_ms: float
    # None where no closed form is offered (a whole prompt in one step).
    closed_tpot_ms: float | None = None
    mean_ttft_ms: float | None = None
    p99_ttft_ms: float | None = None
    closed_mean_ttft_ms: float | None = None
    requests_unfinished: int = Field(ge=0, le=0)


class PrefillResume(CamelModel):
    """What ``max_utilization``'s pauses cost once a resume is a prefill."""

    batch_scheduler_policy: str
    pauses: int
    recomputed_tokens: int
    mean_context_tokens: float
    resume_ms: float
    total_s: float
    share_of_run: float


class PrefillResponse(CamelModel):
    """``GET /api/prefill``."""

    note: str
    finding: str
    config: PrefillConfig
    rows: list[PrefillRow]
    sensitivity: list[PrefillSensitivity]
    runs: list[PrefillRun]
    resume: PrefillResume


# --- the prefill lab and the utilisation control (DCI-303, app/prefill_lab.py) --


class PrefillAttempt(CamelModel):
    """One way to run prompts beside decode: the body of ``POST
    /api/prefill/attempt`` and of the prefill lab's grade route. ``mfu`` is
    the utilisation estimate the reader may move; the twin's own value is
    0.6 and nothing sources it. ``chunk_tokens`` (chunked only): ``None`` is
    the scheduler's rule, the larger of what fits under the memory time and
    the steady-state need."""

    mode: Literal["whole", "chunked", "split"] = "chunked"
    prompt_tokens: int = Field(4_096, ge=128, le=16_384)
    batch: int = Field(32, ge=0, le=128)
    chunk_tokens: int | None = Field(None, ge=1, le=16_384)
    decode_gpus: int = Field(1, ge=0, le=16)
    prefill_gpus: int = Field(0, ge=0, le=16)
    mfu: float = Field(0.6, ge=0.2, le=0.9)


class PrefillOutcome(CamelModel):
    """What the roofline makes of one attempt, at full decode load. Every
    figure is an estimate. ``slowest_gap_ms`` is the step that carries a
    full prompt budget; ``mean_gap_ms`` averages it with the steps that
    carry none, weighted by how often each happens in steady state."""

    attempt: PrefillAttempt
    gpus: int
    memory_ms: float
    need_tokens_per_step: float
    free_tokens_per_step: float
    budget_tokens_per_step: float
    prompt_tokens_per_step: float
    hidden_limit_tokens: float
    compute_bound: bool
    mean_gap_ms: float
    slowest_gap_ms: float
    requests_per_s: float
    requests_per_s_per_gpu: float
    prefill_ms: float
    lone_first_token_ms: float
    limited_by: str
