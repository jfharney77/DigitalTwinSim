"""Data models for the NVIDIA Multi-Instance GPU (MIG) digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, instancePhases, neighboursDisturbed,
cfNeighboursDisturbed, ...), so the React frontend can consume responses
directly. None of the fields here camelize ambiguously, so no explicit
aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is MIG on one NVIDIA H100 80 GB: a GPU cut into GPU instances,
each with its own share of the streaming multiprocessors (SMs), its own
memory slices, its own L2 cache banks and its own copy and decode engines.
Power delivery, the heat sink, the host link and the driver that programs
the partition stay shared. It is the GPU-sized version of the
DellPowerEdgeC6600 twin's argument (a shared plant, isolated tenants), and
the opposite of the PhysicsMX7000 app, where a noisy neighbour is felt by
everyone.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "compute",   # one instance's SM slices
    "cache",     # one instance's L2 cache banks
    "memory",    # one instance's memory slices (capacity and bandwidth)
    "engine",    # one instance's copy, decode and JPEG engines
    "host",      # the PCIe link to the host: shared
    "power",     # the GPU's power delivery: shared
    "cooling",   # the one heat sink or cold plate: shared
    "control",   # the driver's MIG configuration: shared, not in a data path
]

#: The kinds every instance shares. Every other kind must belong to exactly
#: one instance.
PLANT_KINDS = ("host", "power", "cooling", "control")

SlicePhase = Literal[
    "whole",      # one GPU, MIG mode off
    "enable",     # workloads drained, MIG mode on, nothing created yet
    "partition",  # GPU instances created from profiles at fixed placements
    "running",    # four tenants, four workloads
    "saturate",   # instance 2 asks for 2.5x its slice: the long stage
    "fault",      # instance 2's application faults; the others carry on
    "recover",    # instance 2's application restarts inside its instance
    "steady",     # four instances serving again
    # The uncontained-memory-error failure scenario only (``app/scenarios.py``):
    "serving",      # four tenants running, before the error
    "uncontained",  # an uncontained memory error is logged in instance 2
    "reset",        # the neighbours are drained and the whole GPU is reset
    "restored",     # four tenants serving again
    # The shared-power-cap scenario only (``app/scenarios.py``):
    "full",         # all four instances busy at their sizes, at the cap
    "capped",       # instance 2's kernel gets heavier: every clock drops
    "moved",        # remedy: the operator moves the hot job to another GPU
    "derated",      # remedy: a lower guaranteed rate, planned under the cap
]

#: What one GPU instance is doing. Each has its own value on every step.
InstancePhase = Literal[
    "none", "created", "running", "saturated", "faulted",
    # the failure scenario only: the instance exists, its GPU is being reset
    "reset",
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class GpuRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # How much of the GPU this block is, in the units NVIDIA's profile table
    # uses: sevenths of the SMs, eighths of the memory, eighths of the L2
    # cache. Zero where the unit does not apply. The engine's ledger is
    # summed from these, and tests pin the drawn widths to them.
    sm_slices: int = 0
    memory_slices: int = 0
    l2_eighths: int = 0
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class GpuAnatomy(CamelModel):
    """The GPU map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[GpuRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SliceState(CamelModel):
    """One step of the GPU's story; pure data the renderer consumes.

    Work is counted in units: one unit is one hundredth of one SM slice, so
    the GPU in MIG mode has 700. The ``cf_`` fields are the counterfactual:
    the same GPU and the same demand under time-slicing instead of MIG."""

    step: int
    phase: SlicePhase
    label: str
    description: str
    # Region ids in the GPU map lit up at this step.
    active_regions: list[str]
    mig_enabled: bool
    # What each of the four GPU instances is doing, instance 1 first.
    instance_phases: list[InstancePhase] = Field(min_length=4, max_length=4)
    # Processes each tenant is running.
    processes: list[int] = Field(min_length=4, max_length=4)
    # Work each tenant asks for, and what its instance delivers.
    demand_units: list[int] = Field(min_length=4, max_length=4)
    delivered_units: list[int] = Field(min_length=4, max_length=4)
    delivered_total: int
    # The same demand under time-slicing: one equal share of time per process.
    cf_delivered_units: list[int] = Field(min_length=4, max_length=4)
    cf_delivered_total: int
    # Tenants other than instance 2 delivering less than they asked for and
    # less than their own instance's size. Computed. Exists to be zero.
    neighbours_disturbed: int = Field(ge=0)
    # The same count under time-slicing. It is not zero.
    cf_neighbours_disturbed: int = Field(ge=0)
    # Idle capacity in one instance that unmet demand in another could have
    # used, as a percentage of the GPU. The honest cost of the walls.
    idle_capacity_stranded_percent: float = Field(ge=0, le=100)
    cf_idle_capacity_stranded_percent: float = Field(ge=0, le=100)
    # The ledger, summed from the map. Allocated + free is 8 and 7 exactly.
    memory_slices_allocated: int = Field(ge=0, le=8)
    memory_slices_free: int = Field(ge=0, le=8)
    sm_slices_allocated: int = Field(ge=0, le=7)
    sm_slices_free: int = Field(ge=0, le=7)
    # Nominal memory of each instance, from its profile name, in GB.
    instance_memory_gb: list[int] = Field(min_length=4, max_length=4)
    memory_gb_allocated: int
    # One power budget for the whole GPU, in watts (illustrative).
    gpu_watts: int
    # Illustrative wall-clock seconds since the story began.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the saturated instance) gets more.
    cycle_cost: int = 1


class PowerState(SliceState):
    """A step of the shared-power-cap scenario: a ``SliceState`` plus what the
    power cap did to it. A separate class so the other traces' payloads carry
    exactly the fields they always did. Work figures may be fractional here
    (87.5 units is seven eighths of one SM slice)."""

    demand_units: list[int | float] = Field(min_length=4, max_length=4)
    delivered_units: list[int | float] = Field(min_length=4, max_length=4)
    delivered_total: int | float
    cf_delivered_units: list[int | float] = Field(min_length=4, max_length=4)
    cf_delivered_total: int | float
    # Each tenant's watts per unit of work, relative to the default kernel.
    intensities: list[float] = Field(min_length=4, max_length=4)
    # The share of full clock the GPU runs at: 1 unless the cap binds.
    clock_factor: float = Field(gt=0, le=1)
    # What the work would draw above idle at full clock, and the room there is.
    dynamic_watts_demanded: float = Field(ge=0)
    dynamic_watts_available: int = Field(ge=0)
    power_cap_watts: int = Field(ge=0)
    # Work each instance would have delivered at full clock and did not.
    lost_units: list[int | float] = Field(min_length=4, max_length=4)
    # The channel a neighbour was reached through, if any.
    disturbed_by: Literal["power", "reset"] | None = None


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


class SliceResponse(CamelModel):
    trace: list[SliceState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class PowerResponse(SliceResponse):
    trace: list[PowerState]


# --- the lab inputs (future_enhancements/27) ---------------------------------

ProfileName = Literal[
    "", "1g.10gb", "1g.20gb", "2g.20gb", "3g.40gb", "4g.40gb", "7g.80gb",
]


class Scenario(CamelModel):
    """What a learner sets: the partition and what each tenant asks for.

    ``profiles`` is the instance to create in each of the map's four lanes,
    in order of memory-slice position; ``""`` leaves the lane empty. The
    defaults are the happy path's partition and its running-phase demand.
    Demand is in units (one hundredth of an SM slice); ``memory_gb`` is the
    memory each tenant's workload needs to start at all.
    """

    profiles: list[ProfileName] = Field(
        default=["2g.20gb", "2g.20gb", "2g.20gb", "1g.20gb"],
        min_length=4, max_length=4,
    )
    demand_units: list[int] = Field(
        default=[122, 150, 140, 28], min_length=4, max_length=4,
    )
    memory_gb: list[int] = Field(
        default=[16, 16, 16, 16], min_length=4, max_length=4,
    )


class RunState(SliceState):
    """One step of a learner's run: the same ledger as ``SliceState`` for
    the partition the scenario asked for."""

    # The profile created in each lane ("" if none) and its size in units.
    instance_profiles: list[str] = Field(min_length=4, max_length=4)
    instance_units: list[int] = Field(min_length=4, max_length=4)
    # Memory-slice position each instance starts at; -1 if not created.
    instance_starts: list[int] = Field(min_length=4, max_length=4)
    # Memory each tenant needs, and whether its instance is too small for it.
    memory_need_gb: list[int] = Field(min_length=4, max_length=4)
    out_of_memory: list[bool] = Field(min_length=4, max_length=4)
    # Lanes whose profile could not be created: no legal placement left,
    # or no SM slices left.
    placement_errors: int = Field(ge=0)
    # Demand not delivered, in units, summed over the tenants.
    unmet_units: int = Field(ge=0)
    # The tenant the fault step stops: 1 to 4, or 0 if none is running.
    actor: int = Field(ge=0, le=4)


class RunSummary(CamelModel):
    """A run's totals, read off the serving step and the fault step."""

    instances_created: int
    placement_errors: int
    sm_slices_allocated: int
    memory_slices_allocated: int
    tenants_asking: int
    tenants_served: int
    tenants_out_of_memory: int
    demand_units: int
    delivered_units: int
    unmet_units: int
    idle_units: int
    stranded_percent: float
    cf_delivered_units: int
    # At the fault step: neighbours that lost work, MIG and time-slicing.
    neighbours_disturbed: int
    cf_neighbours_disturbed: int


class RunResponse(SliceResponse):
    """``POST /api/slice``: a learner's partition through the same engine."""

    trace: list[RunState]  # type: ignore[assignment]
    inputs: Scenario
    summary: RunSummary
    # The map redrawn for this partition: same lanes, the chosen profiles.
    anatomy: GpuAnatomy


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
    # A paragraph for a technically skilled reader new to GPU sharing; spell
    # out the vocabulary (SM, GPU instance, compute instance, MPS, ...) on
    # first use.
    details: str


class CatalogLink(CamelModel):
    """A link from a catalog category to somewhere in the twin's own UI."""

    label: str
    href: str  # a hash route, e.g. "#plan"


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]
    # Where the category can be tried, when the twin has such a place.
    link: CatalogLink | None = None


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


# --- The placement planner (``app/planner.py``, ``POST /api/plan``) ----------

#: The most profiles one request may name: the most GPU instances any row of
#: NVIDIA's H100 diagram holds. ``tests/test_planner.py`` holds it equal to
#: ``anatomy.MAX_INSTANCES``.
MAX_PLAN_REQUESTS = 7

RefusalReason = Literal["memory", "sm", "placement", "unsupported"]
PlanVerdict = Literal[
    "fits",    # first-fit places every request
    "order",   # the mix fits, but not where first-fit put it
    "cannot",  # no arrangement of this mix fits
]


class PlanRequest(CamelModel):
    """The profiles asked for, in order. Names are checked against the
    anatomy's profile table by the endpoint, which answers 422 for one it
    does not know."""

    requests: list[str] = Field(default_factory=list, max_length=MAX_PLAN_REQUESTS)


class PlanProfile(CamelModel):
    """One row of the profile table, as the planner uses it."""

    name: str
    sm_slices: int
    memory_slices: int
    memory_gb: int
    starts: list[int]  # the memory-slice positions it may start at


class PlanPlacement(CamelModel):
    """One request and what became of it."""

    index: int  # position in the request order, from 0
    profile: str
    memory_slices: int
    sm_slices: int
    start: int | None = None  # memory-slice position; None when refused
    refusal: RefusalReason | None = None
    refusal_text: str = ""
    # Where a refused request is drawn as an outline: the lowest position
    # its profile is listed at.
    outline_start: int | None = None


class PlanRefusedProfile(CamelModel):
    profile: str
    reason: RefusalReason
    reason_text: str


class PlanStranded(CamelModel):
    """What is left once a layout is in place."""

    free_memory_slices: int
    free_memory_positions: list[int]
    free_sm_slices: int
    creatable: list[str]
    refused: list[PlanRefusedProfile]
    # Profiles whose slices are free and which are still refused.
    blocked_by_placement: list[str]


class PlanSide(CamelModel):
    """One allocator's answer to the request list."""

    placements: list[PlanPlacement]
    placed: int
    refused: int
    memory_slices_used: int
    sm_slices_used: int
    stranded: PlanStranded


class PlanResponse(CamelModel):
    """``POST /api/plan``: the same requests through first-fit and through
    the exact search."""

    requests: list[str]
    memory_slices: int
    sm_slices: int
    verdict: PlanVerdict
    verdict_title: str
    verdict_text: str
    first_fit: PlanSide
    # None when no arrangement of the mix fits.
    planner: PlanSide | None = None
    cannot_reason: RefusalReason | None = None
    cannot_text: str = ""


class PlanExample(CamelModel):
    id: str
    label: str
    requests: list[str]
    result: PlanResponse


class PlanOptions(CamelModel):
    """``GET /api/plan``: everything the "Try a layout" panel shows before
    the reader has asked for anything."""

    title: str
    intro: str
    naive_note: str
    scope: str
    supported_note: str
    memory_slices: int
    sm_slices: int
    max_requests: int
    supported_configurations: int
    profiles: list[PlanProfile]
    examples: list[PlanExample]
    sources: list[SourceLink]


# --- Repartition or wait (``app/repartition.py``, ``GET /api/repartition``) --

RepartitionVerdict = Literal["wait", "repartition"]
DrainScope = Literal[
    "affected",  # only the tenants whose own instance changes stop
    "gpu",       # every tenant on the GPU stops
]


class RepartitionPlacement(CamelModel):
    """One tenant's instance in a layout, and what it delivers there."""

    tenant: int
    profile: str
    start: int  # memory-slice position
    memory_slices: int
    sm_slices: int
    demand_units: int
    delivered_units: int
    # True when the tenant holds this same instance in the layout drawn now.
    kept: bool


class RepartitionOption(CamelModel):
    """One change of layout and its ledger. Work is in the engine's units
    per unit time; the break-evens are in drain times."""

    id: str  # "A", "B", ... in the order the options pay for themselves
    placements: list[RepartitionPlacement]
    layout_text: str
    evicted: list[int]  # tenants left without an instance; never hidden
    drained: list[int]  # tenants that deliver nothing for one drain time
    shrunk: list[int]   # tenants given a smaller instance than they hold
    delivered_units: int
    gain_units: int
    drain_loss_units: int   # x one drain time, on the way there
    return_loss_units: int  # x one drain time, on the way back
    break_even_drains: float   # one way, rounded to 2 places
    round_trip_drains: float   # there and back, rounded to 2 places


class RepartitionAdvice(CamelModel):
    """The answer at one drain time, against the trace's own backlog."""

    drain_minutes: int
    # What is left of the backlog for the new layout once the drain is done.
    served_minutes: int
    # The best option's break-evens at this drain time; None when no layout
    # gains anything.
    needed_minutes: float | None = None
    one_way_minutes: float | None = None
    verdict: RepartitionVerdict
    option_id: str | None = None
    text: str


class RepartitionVariant(CamelModel):
    """The option table under one pair of assumptions."""

    id: str
    scope: DrainScope
    shrink: bool
    options: list[RepartitionOption]
    # Options that gain something and are not listed: the same instances
    # handed to the tenants in a way that costs more.
    other_options: int
    advice: list[RepartitionAdvice]


class RepartitionResponse(CamelModel):
    """``GET /api/repartition``: the layouts that would shorten instance 2's
    queue on the ``saturate`` step, what each costs, and the answer at every
    drain time the panel's slider offers."""

    title: str
    intro: str
    # One sentence shown under the ``saturate`` step's own description.
    saturate_note: str
    model_note: str
    drain_note: str
    scope_note: str
    shrink_note: str
    placements_note: str
    scope_label: str
    shrink_label: str
    explain: Explain
    memory_slices: int
    tenants: list[int]
    demand_units: list[int]
    demand_after_units: list[int]
    current: list[RepartitionPlacement]
    delivered_units: int
    queued_units: int
    # The length of the trace's ``saturate`` stage, in minutes.
    backlog_minutes: int
    drain_minutes_default: int
    drain_minutes_min: int
    drain_minutes_max: int
    variants: list[RepartitionVariant]
    sources: list[SourceLink]
