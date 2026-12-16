"""Data models for the NVIDIA Run:ai digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, gpusIdleWhileJobsWait,
guaranteesViolated, regionIds, ...), so the React frontend can consume
responses directly.

The subject is NVIDIA Run:ai, a GPU orchestration platform that runs on
Kubernetes, and its scheduler, which NVIDIA open-sourced as KAI Scheduler.
The trace is one working day on one node pool of 32 GPUs shared by three
projects. Every step carries the whole pool as data: one row per GPU
(``gpus``), one row per workload (``jobs``) and one row per project
(``projects``). Every counter on the state is computed from those tables by
the engine; none is typed in. The same demand is also run under two other
policies, and their counters ride beside the real ones (``counterfactuals``).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "controlplane",  # the Run:ai control plane: projects, departments, quotas, policies
    "scheduler",     # the scheduler (open source as KAI Scheduler): the only thing that binds a GPU
    "department",    # a department: a set of projects with a quota of its own
    "project",       # a project: one team's scheduling queue on this node pool
    "queue",         # that project's pending workloads
    "pool",          # the node pool: one set of GPUs every project draws from
    "node",          # a GPU server in the pool
    "storage",       # shared storage, where training checkpoints are written
]

# Phases, in order: one day on a shared pool.
SchedulePhase = Literal[
    "quotas",   # projects and deserved quotas exist; nothing is running
    "inquota",  # workloads start inside each project's own quota
    "borrow",   # preemptible workloads run over quota on GPUs nobody is using
    "return",   # the owner asks for its quota back; a borrower is told to stop
    "reclaim",  # the borrower is evicted and the owner's workload starts
    "resume",   # the evicted workload restarts from its last checkpoint
    "steady",   # evening: the day's ledger
    # The non-preemptible-over-quota failure scenario only
    # (``app/scenarios.py``; it also uses "inquota" and "steady"):
    "waits",     # a non-preemptible request over quota waits beside idle GPUs
    "unhurt",    # the quota's owner starts with no eviction
    "admitted",  # the request finally fits inside its own quota and starts
]

ProjectId = Literal["vision", "nlp", "robotics"]
JobStatus = Literal["unsubmitted", "pending", "running", "terminating", "done"]
GpuStatus = Literal["idle", "running", "terminating"]
PolicyId = Literal["reclaim", "static", "noreclaim"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PoolRegion(CamelModel):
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


class PoolAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PoolRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class GpuSlot(CamelModel):
    """One GPU at one step."""

    index: int
    # Map region id of the node this GPU is in (anatomy.py).
    node_region: str
    status: GpuStatus = "idle"
    job_id: str | None = None
    project: ProjectId | None = None
    # True when this GPU is beyond its project's deserved quota: borrowed.
    over_quota: bool = False


class JobState(CamelModel):
    """One workload at one step."""

    id: str
    name: str
    project: ProjectId
    # Run:ai's workload categories; the default priority follows from them.
    category: Literal["build", "train", "deploy"]
    gpus: int = Field(ge=1)
    # A gang: all of its GPUs are bound together or none are.
    priority: int
    preemptible: bool
    status: JobStatus
    # Minutes of work this workload has done and still holds.
    progress_minutes: int = Field(ge=0)
    # Minutes of that work saved in a checkpoint on shared storage.
    checkpointed_minutes: int = Field(ge=0)
    # Minutes between periodic checkpoints; None for services.
    checkpoint_interval_minutes: int | None = None
    # GPU-minutes of work thrown away by evictions so far.
    lost_gpu_minutes: int = Field(ge=0)
    evictions: int = Field(ge=0)
    # Minutes spent pending since it was submitted.
    waited_minutes: int = Field(ge=0)
    # True while pending with room for it inside its project's quota.
    entitled: bool = False


class ProjectState(CamelModel):
    """One project's line of the ledger at one step."""

    id: ProjectId
    name: str
    region: str
    queue_region: str
    # Deserved quota on this node pool, in GPUs.
    quota: int
    allocated: int
    # allocated == within_quota + over_quota, always.
    within_quota: int
    over_quota: int
    # Quota the project is not using right now: what there is to lend.
    unused_quota: int
    pending_jobs: int


class PolicyCounters(CamelModel):
    """The same day's demand under one policy, at one step."""

    policy: PolicyId
    gpus_allocated: int
    gpus_idle: int
    jobs_pending: int
    gpus_idle_while_jobs_wait: int
    guarantees_violated: int
    # Cumulative minutes a project waited for GPUs inside its own quota.
    owner_wait_minutes: int
    evictions: int
    lost_gpu_minutes: int
    useful_gpu_minutes: int
    idle_gpu_minutes: int


class ScheduleState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: SchedulePhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Wall clock for the reader, "HH:MM". Illustrative.
    clock: str
    # The pool, as data. Every counter below is computed from these tables.
    gpus: list[GpuSlot]
    jobs: list[JobState]
    projects: list[ProjectState]
    pool_gpus: int
    gpus_allocated: int
    gpus_idle: int
    # GPUs running beyond their project's quota right now.
    gpus_borrowed: int
    jobs_pending: int
    # GPUs held by a workload that has been told to stop.
    gpus_terminating: int
    # Exists to be 0: idle GPUs that a waiting workload would fit on.
    gpus_idle_while_jobs_wait: int = Field(ge=0, le=0)
    # Exists to be 0: projects waiting for GPUs inside their own quota with
    # nothing being freed for them.
    guarantees_violated: int = Field(ge=0, le=0)
    owner_wait_minutes: int = Field(ge=0)
    evictions: int = Field(ge=0)
    # The honest cost: work done since the last checkpoint and thrown away.
    lost_gpu_minutes: int = Field(ge=0)
    # Cumulative GPU-minutes, an exact ledger:
    #   allocated + idle == pool x elapsed
    #   allocated == useful + lost + terminating
    allocated_gpu_minutes: int = Field(ge=0)
    idle_gpu_minutes: int = Field(ge=0)
    useful_gpu_minutes: int = Field(ge=0)
    terminating_gpu_minutes: int = Field(ge=0)
    # The same demand under the other two policies.
    counterfactuals: list[PolicyCounters]
    # Minutes since the start of the day's trace (07:00).
    elapsed_minutes: int
    # UI dwell ticks; the eviction gets the most.
    cycle_cost: int = 1


class FailureScheduleState(ScheduleState):
    """A step of the failure scenario. The happy path's state refuses any
    value but 0 for ``gpus_idle_while_jobs_wait``; the scenario exists to
    show that counter leaving 0, so this class lets it. The guarantee
    counter keeps its bound: it must still be 0."""

    gpus_idle_while_jobs_wait: int = Field(ge=0)


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the happy path or a failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What must still hold while the failure plays.
    holds: str
    # What is sourced and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class JobInfo(CamelModel):
    """A workload as submitted: the demand, before any policy touches it."""

    id: str
    name: str
    project: ProjectId
    category: Literal["build", "train", "deploy"]
    gpus: int
    priority: int
    preemptible: bool
    submit_clock: str
    # Minutes of work it needs; None for a service that runs all day.
    work_minutes: int | None = None
    checkpoint_interval_minutes: int | None = None


class ProjectInfo(CamelModel):
    id: ProjectId
    name: str
    quota: int


class PolicyInfo(CamelModel):
    id: PolicyId
    name: str
    summary: str


class PoolInfo(CamelModel):
    """The setup, served beside the trace so the UI lists it, not asserts it."""

    name: str
    pool_gpus: int
    nodes: int
    gpus_per_node: int
    projects: list[ProjectInfo]
    jobs: list[JobInfo]
    policies: list[PolicyInfo]


class ScheduleResponse(CamelModel):
    trace: list[ScheduleState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    pool: PoolInfo
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# --- the lab inputs (future_enhancements/27) ---------------------------------

#: The eight workloads of the day's demand, by id (``engine._DEMAND``).
WORKLOAD_IDS = (
    "v-serve", "n-notebooks", "r-sim", "v-train",
    "v-sweep", "r-policy", "r-explore", "n-finetune",
)

# Phases of a reader's run. They name the time of day, not what the
# scheduler did, because that depends on what the reader configured.
RunPhase = Literal[
    "open",      # the day opens: quotas declared, nothing submitted
    "morning",   # the first workloads are submitted
    "midday",    # more arrive than the quotas cover; the pool fills
    "request",   # an afternoon request arrives to a full pool
    "settled",   # one minute later: what the scheduler did about it
    "evening",   # the first long training has finished
    "close",     # the day's ledger
]


class Scenario(CamelModel):
    """What a learner sets: the policy, the quotas, one checkpoint interval
    and which of the day's workloads are submitted.

    The defaults are the happy path's own day, so ``Scenario()`` is the day
    ``GET /api/schedule`` plays. Robotics' quota is not an input: quotas
    must add up to the pool, so it is whatever Vision and NLP leave.
    """

    policy: PolicyId = "reclaim"
    vision_quota: int = Field(12, ge=0, le=32)
    nlp_quota: int = Field(12, ge=0, le=32)
    # Minutes between the Vision sweep's checkpoints.
    sweep_checkpoint_minutes: int = Field(45, ge=15, le=120)
    workloads: list[str] = Field(default_factory=lambda: list(WORKLOAD_IDS))

    @model_validator(mode="after")
    def _fits_the_pool(self) -> "Scenario":
        if self.vision_quota + self.nlp_quota > 32:
            raise ValueError("Vision's and NLP's quotas add up to more than the pool of 32")
        unknown = [w for w in self.workloads if w not in WORKLOAD_IDS]
        if unknown or len(set(self.workloads)) != len(self.workloads):
            raise ValueError(f"workloads must be distinct ids from {WORKLOAD_IDS}")
        return self


class RunState(ScheduleState):
    """One step of a learner's run. The same tables and ledgers as
    ``ScheduleState``; under a static partition or with reclaim off the two
    counters that exist to be 0 on the happy path can count, so they may."""

    phase: RunPhase  # type: ignore[assignment]
    gpus_idle_while_jobs_wait: int = Field(ge=0)
    guarantees_violated: int = Field(ge=0)
    # The policy this run follows; the other two ride as counterfactuals.
    policy: PolicyId


class RunSummary(CamelModel):
    """The run's totals at the end of the day, read off the same tables."""

    policy: PolicyId
    vision_quota: int
    nlp_quota: int
    robotics_quota: int
    workloads_submitted: int
    useful_gpu_minutes: int
    lost_gpu_minutes: int
    idle_gpu_minutes: int
    evictions: int
    owner_wait_minutes: int
    # The largest value either hero counter reached on any step.
    peak_idle_while_jobs_wait: int
    peak_guarantees_violated: int
    # Minutes each project's workloads spent pending, summed.
    vision_wait_minutes: int
    nlp_wait_minutes: int
    robotics_wait_minutes: int
    elapsed_minutes: int


class RunResponse(ScheduleResponse):
    """``POST /api/schedule``: a learner's scenario run by the same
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


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to GPU scheduling;
    # spell out jargon (quota, over quota, reclaim, gang ...) on first use.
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


# --- checkpoint intervals from the interruption rate (DCI-104) ---------------
#
# ``GET /api/checkpointing`` serves the same day with each training
# workload's checkpoint interval worked out from how often it is interrupted
# (``app/checkpoint_day.py``). Its states extend the ones above, so the
# default trace's models, and its bytes, are untouched.

QuotaState = Literal["borrowing", "inquota"]


class CheckpointJobState(JobState):
    """A workload's row with what its checkpoints cost and why it writes them
    when it does. The four reasons are ``None`` unless the workload is a
    training workload holding GPUs."""

    # "borrowing" while any of its GPUs is over quota, else "inquota".
    quota_state: QuotaState | None = None
    # Mean minutes between interruptions in that state (an estimate).
    interrupt_mean_minutes: float | None = None
    # False when the interval reaches the end of the work: nothing is written
    # before the workload finishes.
    periodic_writes: bool = False
    # First-order waste at the interval in use: share written + share lost.
    waste_rate: float | None = None
    # Completed checkpoint writes, and what they cost.
    checkpoint_writes: int = Field(0, ge=0)
    checkpointing_gpu_minutes: int = Field(0, ge=0)


class CheckpointPolicyCounters(PolicyCounters):
    checkpointing_gpu_minutes: int = Field(0, ge=0)


class CheckpointScheduleState(ScheduleState):
    """A step of the day under ``checkpoint_policy = "young"``. The
    GPU-minute ledger gains a term:
    ``allocated == useful + lost + terminating + checkpointing``."""

    jobs: list[CheckpointJobState]  # type: ignore[assignment]
    counterfactuals: list[CheckpointPolicyCounters]  # type: ignore[assignment]
    checkpointing_gpu_minutes: int = Field(0, ge=0)


class CheckpointEstimate(CamelModel):
    """One input of the interval, with its unit and where it comes from."""

    id: str
    symbol: str
    name: str
    value: float
    unit: str
    basis: str


class IntervalRow(CamelModel):
    """One workload state: its interruption interval, the interval that
    follows from it, and the waste at each fixed habit beside the optimum."""

    quota_state: QuotaState
    gpus: int
    interrupt_mean_minutes: float
    approximation: Literal["young", "daly"]
    optimal_interval_minutes: float
    # Parallel to ``CheckpointModel.habit_minutes``.
    waste_at_habits: list[float]
    waste_at_optimum: float


class CheckpointModel(CamelModel):
    """Everything the interval rests on, served beside the trace so the page
    states its estimates in the engine's own words."""

    policy: Literal["young"] = "young"
    write_minutes: int
    borrow_mean_minutes: int
    gpu_mtbf_hours: int
    # What the default borrow mean was read from: the day's own reclaims.
    reclaims_observed: int
    borrowed_minutes_before_reclaim: int
    estimates: list[CheckpointEstimate]
    # The fixed intervals the default day uses, for comparison.
    habit_minutes: list[int]
    rows: list[IntervalRow]
    # The borrower's interval in whole minutes, and the expected minutes of
    # work one reclaim costs at it (half an interval) beside the fixed habit.
    borrower_interval_minutes: int
    expected_loss_minutes: float
    fixed_interval_minutes: int
    fixed_expected_loss_minutes: float
    # The day's own single draw, under each checkpoint policy.
    lost_gpu_minutes: int
    checkpointing_gpu_minutes: int
    fixed_lost_gpu_minutes: int
    caveats: list[str]


class CheckpointResponse(ScheduleResponse):
    """``GET /api/checkpointing``: the day with intervals from the
    interruption rate, in the default trace's shape plus the model."""

    trace: list[CheckpointScheduleState]  # type: ignore[assignment]
    checkpointing: CheckpointModel


class FailureScheduleResponse(ScheduleResponse):
    """The failure scenario's response: the same shape, with states that may
    carry a non-zero ``gpusIdleWhileJobsWait``."""

    trace: list[FailureScheduleState]  # type: ignore[assignment]


# --- node topology (DCI-103) -------------------------------------------------
# ``GET /api/topology`` serves the day (or the split-gang day) placed either
# flat, as the day has always been placed, or by server. Its states extend the
# default ones, so ``GET /api/schedule`` is untouched.

Placement = Literal["flat", "node"]


class TopologyGpuSlot(GpuSlot):
    # The server, 1 to 4, as the map numbers them.
    node: int


class TopologyJobState(JobState):
    # Servers the workload's GPUs are in; empty when it holds none.
    nodes: list[int] = Field(default_factory=list)
    straddles: bool = False
    # Share of a training step that is non-overlapped gradient exchange on a
    # whole server (illustrative, per workload); None for services.
    comm_fraction: float | None = None
    # sigma: how much longer a step takes where it is placed now (1.0 on one
    # server; hierarchical all-reduce). None when it holds no GPUs or has no
    # gradient exchange.
    step_slowdown: float | None = None
    moves: int = Field(0, ge=0)
    consolidation_lost_gpu_minutes: int = Field(0, ge=0)


class TopologyPolicyCounters(PolicyCounters):
    gangs_straddling: int = Field(0, ge=0)
    gpus_stranded_for_gangs: int = Field(0, ge=0)
    consolidation_lost_gpu_minutes: int = Field(0, ge=0)


class ConsolidationDecision(CamelModel):
    """One consolidation the scheduler priced at this step."""

    gang: str
    node: int
    movers: list[str]
    # GPU-minutes: sum(gpus x (minutes since checkpoint + restart)).
    cost_gpu_minutes: int
    # GPU-minutes: gang GPUs x the longest remaining work on that server.
    benefit_gpu_minutes: int
    moved: bool


class TopologyScheduleState(ScheduleState):
    """A step of the day under a placement. ``gpusIdleWhileJobsWait`` is
    topology-aware under ``node`` (a waiting gang counts only if a placement
    exists) and keeps its bound. ``guaranteesViolated`` is topology-aware too,
    and may leave 0: by-server placement without consolidation can leave an
    owner waiting inside its quota with the GPUs idle."""

    gpus: list[TopologyGpuSlot]  # type: ignore[assignment]
    jobs: list[TopologyJobState]  # type: ignore[assignment]
    counterfactuals: list[TopologyPolicyCounters]  # type: ignore[assignment]
    guarantees_violated: int = Field(ge=0)
    placement: Placement
    gangs_straddling: int = Field(0, ge=0)
    # Idle GPUs while a whole-server gang waits, the count covers it and no
    # server is empty.
    gpus_stranded_for_gangs: int = Field(0, ge=0)
    consolidation_lost_gpu_minutes: int = Field(0, ge=0)
    # Estimate: GPU-minutes a straddling training workload would spend
    # waiting on the network if the slowdown applied (cumulative). The trace
    # itself credits full progress.
    straddle_cost_gpu_minutes: int = Field(0, ge=0)
    consolidations: list[ConsolidationDecision] = Field(default_factory=list)
    placement_note: str = ""


class GangCrossover(CamelModel):
    """Section 2: when waiting for a whole server beats starting split."""

    job_id: str
    gpus: int
    work_minutes: int
    comm_fraction: float
    sigma_hierarchical: float
    sigma_flat_ring: float
    # Waiting is worth it while the extra wait is below T x (sigma - 1).
    wait_worth_hierarchical_minutes: float
    wait_worth_flat_ring_minutes: float


class FragmentationRow(CamelModel):
    load: float
    placement: str
    wait_gang_minutes: float
    wait_smaller_minutes: float
    stranded_share: float
    straddling_share: float


class ConsolidationRow(CamelModel):
    label: str
    wait_gang_minutes: float
    wait_smaller_minutes: float
    lost_share_of_busy: float
    moves_per_day: float


class TopologyModel(CamelModel):
    scenario: str
    placement: Placement
    consolidate: bool
    nvlink_gb_per_s: float
    scale_out_gb_per_s: float
    # B_n / B_x
    link_ratio: float
    ratio_flat_ring_two_servers: float
    ratio_hierarchical_two_servers: float
    restart_minutes: int
    gangs: list[GangCrossover]
    estimates: list[CheckpointEstimate]
    fragmentation: list[FragmentationRow]
    consolidation: list[ConsolidationRow]
    simulated_hours: float
    ctmc_exact: float
    ctmc_simulated: float
    caveats: list[str]


class TopologyResponse(ScheduleResponse):
    trace: list[TopologyScheduleState]  # type: ignore[assignment]
    topology: TopologyModel


# --- a power budget for the pool (DCI-128) -----------------------------------
# ``GET /api/power`` divides a watt budget among the workloads holding GPUs at
# each step of the day. The day itself is untouched.

PowerPolicy = Literal["marginal", "equal", "cap", "borrowers", "weighted"]


class PowerWorkload(CamelModel):
    id: str
    gpus: int
    quota_status: Literal["in", "over"]
    pinned: bool
    # Estimates: memory-bound share and duty.
    mem_bound: float
    duty: float
    # One clock for the whole gang (Lemma 1), as a fraction of full.
    phi: float
    # The per-GPU power limit that clock needs, in whole watts.
    cap_w_per_gpu: int
    # Step rate relative to full clock.
    rate: float
    # Throughput per extra kW per GPU at this clock (weighted under
    # ``weighted``); equal to lambda for every gang strictly inside its bounds
    # under the marginal policies.
    marginal_per_kw: float


class PowerPolicyResult(CamelModel):
    policy: str
    name: str
    throughput_fraction: float
    power_w: float
    feasible: bool
    cap_w: float | None = None


class PowerStep(CamelModel):
    step: int
    clock: str
    gpus_idle: int
    full_w: float
    budget_w: float
    pool_w: float
    feasible: bool
    # Throughput per extra kW per GPU at the optimum; None when the budget
    # does not bind or cannot be met.
    lambda_per_kw: float | None = None
    throughput_fraction: float
    workloads: list[PowerWorkload]
    # Exists to be 0 (Lemma 1): watts drawn above what each gang's slowest
    # GPU lets it use.
    watts_wasted_at_barriers: float = Field(ge=0, le=0)
    policies: list[PowerPolicyResult]
    # Evicting the borrower holding the most over-quota GPUs instead of
    # slowing; None when nothing is borrowed.
    evict_id: str | None = None
    evict_idle_fraction: float | None = None
    evict_powered_down_fraction: float | None = None


class PowerTableRow(CamelModel):
    budget_pct: int
    budget_w: float
    fractions: list[PowerPolicyResult]


class PowerModel(CamelModel):
    budget_pct: int
    policy: str
    pmax_w: float
    idle_fraction: float
    dvfs_alpha: float
    phi_min: float
    estimates: list[CheckpointEstimate]
    # The 11:00 allocation (step 4) at 90, 80, 70 and 60 % of full power.
    table_step: int
    table: list[PowerTableRow]
    caveats: list[str]


class PowerResponse(CamelModel):
    steps: list[PowerStep]
    power: PowerModel


# --- an owner that keeps coming back (TI-054) --------------------------------


class ThrashInput(CamelModel):
    """A periodic owner against the borrowing sweep. All in whole minutes;
    every default is an estimate chosen for the twin."""

    model_config = {**CamelModel.model_config, "extra": "forbid"}

    period: int = Field(30, ge=10, le=240)
    owner_minutes: int = Field(10, ge=1, le=120)
    checkpoint: int = Field(30, ge=1, le=240)
    restart: int = Field(2, ge=0, le=30)
    min_runtime: int = Field(0, ge=0, le=240)
    grace: int = Field(0, ge=0, le=5)

    @model_validator(mode="after")
    def owner_leaves_a_gap(self) -> "ThrashInput":
        if self.owner_minutes >= self.period:
            raise ValueError("ownerMinutes must be less than period")
        return self


class ThrashSegment(CamelModel):
    """A stretch of the day on the sweep's GPUs."""

    kind: Literal["restart", "saved", "lost", "open", "write", "owner"]
    start: int
    end: int
    window: int
    start_clock: str
    gpus_allocated: int


class ThrashSweepPoint(CamelModel):
    min_runtime: int
    saved_minutes_per_window: int
    saved_gpu_minutes: int
    saved_share: float
    owner_wait_minutes: int


class ThrashResponse(CamelModel):
    inputs: ThrashInput
    borrower_name: str
    borrower_gpus: int
    day_minutes: int
    write_minutes: int
    owner_window_minutes: int
    held_minutes: int
    first_save_minutes: int
    saved_minutes_per_window: int
    cycle_minutes: int
    owner_jobs: int
    owner_wait_minutes_per_job: int
    owner_wait_minutes_total: int
    borrower_gpu_minutes: int
    owner_gpu_minutes: int
    saved_gpu_minutes: int
    busy_gpu_minutes_that_saved_nothing: int
    restart_gpu_minutes: int
    lost_gpu_minutes: int
    writing_gpu_minutes: int
    open_gpu_minutes: int
    saved_share: float
    exit_saves: bool
    intro: str
    verdict: str
    min_runtime_caption: str
    grace_caption: str
    guarantee: str
    segments: list[ThrashSegment]
    sweep: list[ThrashSweepPoint]
