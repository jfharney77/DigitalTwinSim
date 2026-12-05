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


class FailureScheduleResponse(ScheduleResponse):
    """The failure scenario's response: the same shape, with states that may
    carry a non-zero ``gpusIdleWhileJobsWait``."""

    trace: list[FailureScheduleState]  # type: ignore[assignment]
