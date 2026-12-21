"""Data models for the PowerEdge R570 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, serverCount, strandedCores,
strandedMemoryGb, openedBy, ...), so the React frontend can consume responses
directly.

The subject is the Dell PowerEdge R570: a 2U rack server with one Intel
Xeon 6 socket and 16 DDR5 slots. It shares its construction with the R770
(``DellPowerEdgeR770/`` tells that power-on story), so this twin tells a
different one. It is a sizing twin: a fleet of workloads is packed onto R570s
and the trace records, for every server that had to be opened, which resource
ran out on the one before it. The memory ceiling depends on the core type
Dell's manual lists (1 TB with an E-core processor, 4 TB with a P-core
processor), so the same fleet runs out of different things on the two.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",       # the front drive bay and its backplane
    "cooling",       # the fan wall: up to six fans
    "cpu",           # the one Intel Xeon 6 socket
    "memory",        # two banks of eight DDR5 slots
    "hpm",           # the rest of the host processor module
    "distribution",  # the power interposer board between supplies and HPM
    "accelerator",   # the three double-wide accelerator positions
    "network",       # the OCP NIC 3.0 card
    "boot",          # the BOSS-N1 DC-MHS boot module
    "scm",           # the DC-SCM card carrying iDRAC10
    "power",         # the two power supply bays
]

# The trace's phases, in order.
PackPhase = Literal[
    "fleet",    # the workloads are listed; no server has been opened
    "pack",     # one workload is placed per step
    "packed",   # every workload is placed; what is left over is counted
    "fault",    # power feed A is lost: PSU 1 goes dark in every server
    "outcome",  # what is still running
]

#: Why a server was opened. ``first`` is the first server, which nothing
#: forced; a later one names the resource that ran out. ``spare`` is the empty
#: server an N+1 policy adds, which nothing packed forced either.
OpenedBy = Literal["first", "cores", "memory", "accelerators", "power", "spare"]

SparePolicy = Literal["none", "n+1"]

CoreType = Literal["e-core", "p-core"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class NodeRegion(CamelModel):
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


class NodeAnatomy(CamelModel):
    """The server floorplan, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[NodeRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


# --- The engine's inputs ----------------------------------------------------


class Processor(CamelModel):
    """One processor choice. Core counts are Dell's configurator's; the
    memory ceiling is the largest configuration Dell's manual lists for the
    core type."""

    id: str
    name: str
    core_type: CoreType
    cores: int = Field(gt=0)
    threads: int = Field(gt=0)
    memory_ceiling_gb: int = Field(gt=0)
    #: The module that reaches the ceiling, as Dell's manual lists it.
    largest_dimm_gb: int = Field(gt=0)


class PowerSupply(CamelModel):
    """A power-supply configuration: how many supplies and what one is rated."""

    id: str
    name: str
    supplies: Literal[1, 2]
    redundant: bool
    rated_watts: int = Field(gt=0)
    #: Dell's wording for the arrangement, e.g. "1+0".
    arrangement: str


class Workload(CamelModel):
    """One thing to place. ``watts`` is an illustrative estimate."""

    name: str
    kind: str
    vcpus: int = Field(gt=0)
    memory_gb: int = Field(gt=0)
    accelerators: int = Field(ge=0)
    watts: int = Field(ge=0)


class WorkloadGroup(CamelModel):
    """A row of the fleet table: ``count`` identical workloads."""

    kind: str
    label: str
    count: int = Field(gt=0)
    vcpus: int
    memory_gb: int
    accelerators: int
    watts: int


class Fleet(CamelModel):
    id: str
    name: str
    summary: str
    groups: list[WorkloadGroup]


class Scenario(CamelModel):
    """Everything the engine needs. Built in ``presets.py``; resolved from an
    id in ``main.py``."""

    id: str
    fleet: Fleet
    processor: Processor
    power: PowerSupply
    #: vCPUs offered per physical core, in percent. 100 is one for one.
    overcommit_percent: int = Field(default=100, gt=0)
    #: Illustrative draw of an R570 with nothing placed on it.
    base_watts: int = Field(default=150, ge=0)
    #: Double-wide accelerator positions per server (Dell: up to three).
    accelerator_slots: int = Field(default=3, ge=0)
    #: "n+1" keeps enough servers that any one of them can be lost.
    spare_policy: SparePolicy = "none"
    #: Memory set aside on every server for a host operating system. Zero, the
    #: default, reserves nothing; any other value is the caller's estimate.
    host_reserve_gb: int = Field(default=0, ge=0, le=512)

    @model_serializer(mode="wrap")
    def _omit_defaults(self, handler):
        """A scenario that uses neither input is served as it always was."""
        data = handler(self)
        for name, camel, default in (
            ("spare_policy", "sparePolicy", "none"),
            ("host_reserve_gb", "hostReserveGb", 0),
        ):
            if getattr(self, name) == default:
                data.pop(name, None)
                data.pop(camel, None)
        return data


# --- The engine's output ----------------------------------------------------


class ServerState(CamelModel):
    """One R570 in the fleet, at one step."""

    index: int  # 1-based
    opened_by: OpenedBy
    workloads: int
    used_cores: int
    core_limit: int
    used_memory_gb: int
    memory_limit_gb: int
    used_accelerators: int
    accelerator_limit: int
    used_watts: int
    watt_limit: int
    #: Supplies fitted, and supplies still delivering power.
    psus_fitted: int
    psus_live: int
    powered: bool
    #: True when no workload still waiting could fit here.
    closed: bool


class PackState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PackPhase
    label: str
    description: str
    # Region ids in the anatomy lit at this step: the resources in use on the
    # server the step touched.
    active_regions: list[str]
    # The workload this step handled, the server it went to (1-based), and,
    # when that server was opened on this step, what forced it.
    workload: Workload | None = None
    target_server: int | None = None
    opened_by: OpenedBy | None = None
    servers: list[ServerState]
    server_count: int = Field(ge=0)
    workloads_total: int
    workloads_placed: int = Field(ge=0)
    workloads_unplaceable: int = Field(ge=0)
    workloads_remaining: int = Field(ge=0)
    # The core ledger: used + stranded + open == bought, on every step.
    bought_cores: int = Field(ge=0)
    used_cores: int = Field(ge=0)
    stranded_cores: int = Field(ge=0)
    open_cores: int = Field(ge=0)
    # The memory ledger, same identity.
    bought_memory_gb: int = Field(ge=0)
    used_memory_gb: int = Field(ge=0)
    stranded_memory_gb: int = Field(ge=0)
    open_memory_gb: int = Field(ge=0)
    used_accelerators: int = Field(ge=0)
    bought_accelerator_slots: int = Field(ge=0)
    # Watts drawn by servers that still have power (illustrative).
    fleet_watts: int = Field(ge=0)
    # Servers by what opened them. The five sum to server_count.
    opened_first: int = Field(ge=0)
    opened_by_cores: int = Field(ge=0)
    opened_by_memory: int = Field(ge=0)
    opened_by_accelerators: int = Field(ge=0)
    opened_by_power: int = Field(ge=0)
    # The empty spare, counted only in an N+1 scenario (absent otherwise).
    opened_as_spare: int | None = None
    # Servers with any resource above its limit. Exists to be zero.
    servers_over_limit: int = Field(ge=0)
    # The fault's result.
    servers_dark: int = Field(ge=0)
    workloads_offline: int = Field(ge=0)
    # UI dwell ticks: opening a server and the fault get more.
    cycle_cost: int = 1

    @model_serializer(mode="wrap")
    def _omit_absent_spare(self, handler):
        data = handler(self)
        if self.opened_as_spare is None:
            data.pop("opened_as_spare", None)
            data.pop("openedAsSpare", None)
        return data


class ScenarioInfo(CamelModel):
    """One playable trace: a fleet, a processor and a power arrangement."""

    id: str
    title: str
    summary: str
    fleet_id: str
    fleet_name: str
    processor_id: str
    processor_name: str
    power_id: str
    power_name: str
    spare_policy: SparePolicy = "none"

    @model_serializer(mode="wrap")
    def _omit_no_spare(self, handler):
        data = handler(self)
        if self.spare_policy == "none":
            data.pop("spare_policy", None)
            data.pop("sparePolicy", None)
        return data


class Move(CamelModel):
    """A workload of a lost server, and the server that can take it."""

    name: str
    to_server: int


class ServerLoss(CamelModel):
    """Whether one server's workloads find room on the others (a capacity
    check by first fit, not a model of the restart)."""

    server: int
    moved: list[Move]
    homeless: list[Workload]


class Outcome(CamelModel):
    """What a scenario's trace ends with. Computed by the engine from the
    trace, never typed in."""

    scenario_id: str
    processor_id: str
    processor_name: str
    cores: int
    memory_ceiling_gb: int
    server_count: int
    #: The resource that opened the most servers, or None when one server held
    #: everything.
    binding: OpenedBy | None
    stranded_cores: int
    stranded_memory_gb: int
    workloads_unplaceable: int
    workloads_offline: int
    #: Workloads with nowhere to go after the worst single server loss.
    homeless_on_worst_loss: int = Field(ge=0)
    #: Fewest servers at which every single loss re-places, by this method.
    servers_for_n_plus_one: int = Field(ge=0)
    #: The fewest servers the fleet's totals alone would need: the largest,
    #: over the four resources, of the placeable fleet's total divided by one
    #: server's limit, rounded up. A lower bound on any packing, not a count
    #: first fit reaches; it ignores that a workload cannot be split.
    volume_bound: int = Field(default=0, ge=0)
    #: The resource whose total sets that bound (ties in the engine's
    #: RESOURCES order), or None for an empty fleet.
    volume_bound_by: OpenedBy | None = None


class BoundRow(CamelModel):
    """Whether one scenario's server count is proved the fewest (DCI-274).

    ``bound_servers`` is a number no packing by any method can go below: the
    larger of the volume bound (totals over one server's limits) and the
    big-item bound (workloads over half a server in some resource cannot
    share one). The spare a scenario may keep is not part of either count."""

    scenario_id: str
    #: Servers first-fit decreasing opened, without any spare.
    packed_servers: int = Field(ge=0)
    bound_servers: int = Field(ge=0)
    bound_kind: Literal["volume", "big-item", "none"]
    bound_resource: OpenedBy | None = None
    volume_servers: int = Field(ge=0)
    volume_resource: OpenedBy | None = None
    big_item_servers: int = Field(ge=0)
    big_item_resource: OpenedBy | None = None
    #: packed_servers minus bound_servers. Zero proves the count.
    servers_above_bound: int = Field(ge=0)
    proved_fewest: bool
    #: The reason in one sentence, leveled like the trace prose.
    sentence: str


class BoundsResponse(CamelModel):
    rows: list[BoundRow]
    #: What the two bounds are and what a zero does and does not prove.
    note: str


class PackResponse(CamelModel):
    trace: list[PackState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The landing prose, leveled like every other block of text in the app.
    intro_title: str = ""
    intro: str = ""
    # What was run, so the page prints inputs it was sent, not constants.
    scenario: Scenario | None = None
    outcome: Outcome | None = None
    # The same fleet and power arrangement on each processor choice.
    comparison: list[Outcome] = Field(default_factory=list)
    # Each server of the packed fleet failed in turn.
    losses: list[ServerLoss] = Field(default_factory=list)
    loss_note: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category slots into (ids from anatomy.py).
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
    #: The scenario whose trace plays this use case, for the page's link.
    scenario_id: str | None = None
