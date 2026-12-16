"""Data models for the PowerEdge R9825 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, workloadsStranded, oldServersRetired,
...), so the React frontend can consume responses directly. None of the
fields here camelize ambiguously, so no explicit aliases are needed. If you
add one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the Dell PowerEdge R9825: a 3U, two-socket server on AMD's
6th-generation EPYC processors (code name Venice), with up to 256 cores per
processor and 512 in the box. The twin does not trace a power-on. It traces a
consolidation: thirteen older two-socket servers hand their workloads to one
R9825 and are switched off. The map draws both sides, the old row and the new
server, and the trace keeps a ledger of where every workload is.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "legacy",      # one of thirteen older 2U two-socket servers
    "network",     # the data-centre network the workloads cross
    "footprint",   # the R9825's 3U, drawn at the old row's scale
    "storage",     # the front E3.S drive bay
    "cooling",     # five hot-swap fans
    "cpu",         # two AMD EPYC Venice sockets
    "memory",      # four banks of eight DDR5 slots
    "pcie",        # PCIe Gen6 risers
    "management",  # iDRAC, the management controller
    "power",       # two hot-swap power supplies
]

#: The kinds that draw the opened-up R9825 (everything except the old row,
#: the network between, and the to-scale footprint).
NEW_SERVER_KINDS = frozenset(
    {"storage", "cooling", "cpu", "memory", "pcie", "management", "power"}
)

# Consolidation phases, in order.
ConsolidatePhase = Literal[
    "legacy",        # thirteen old servers carry everything
    "rack",          # the R9825 is racked; no power yet
    "power",         # AC applied; only the management controller is awake
    "post",          # processors and memory come up: 512 cores online
    "join",          # the server joins the cluster; the sum is checked
    "pilot",         # one old server's workloads move first
    "migrate",       # the other twelve follow (the long stage)
    "soak",          # both sides powered; the old row is the way back
    "retire",        # the old row is powered off
    "reclaim",       # the old row is pulled from the rack
    "consolidated",  # one server, every workload, 3U
]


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
    """The map, annotated. ``width``/``height`` set the viewBox."""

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


class ConsolidateState(CamelModel):
    """One step of the consolidation; pure data the renderer consumes."""

    step: int
    phase: ConsolidatePhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # The workload ledger. on_old + on_new + stranded == total on every step.
    workloads_total: int = Field(ge=0)
    workloads_on_old: int = Field(ge=0)
    workloads_on_new: int = Field(ge=0)
    # The same plan server by server, for the map: the workloads each old
    # server holds (13 entries, old-s01 first) and whether it has power.
    old_per_server: list[int] = Field(default_factory=list)
    old_powered_per_server: list[bool] = Field(default_factory=list)
    # Workloads sitting on a server that is powered off, or missing from the
    # ledger altogether. Exists to be zero; computed from the per-server plan.
    workloads_stranded: int = Field(ge=0)
    # One planned restart per workload moved: the old row is Intel and the
    # new server is AMD, so nothing migrates live.
    planned_restarts: int = Field(ge=0)
    # The old row, counted from the per-server plan.
    old_servers_powered: int = Field(ge=0)
    old_servers_retired: int = Field(ge=0)  # drained AND powered off
    # The capacity side. Committed never exceeds online; a new core is
    # counted as worth exactly one old core, with no performance credit.
    cores_online_new: int = Field(ge=0)
    cores_committed_new: int = Field(ge=0)
    # The power ledger (illustrative watts). old + new == total.
    old_watts: int = Field(ge=0)
    new_watts: int = Field(ge=0)
    total_watts: int = Field(ge=0)
    # Rack units occupied by both sides together.
    rack_units_occupied: int = Field(ge=0)
    # Illustrative hours since the project started.
    elapsed_hours: int
    # UI dwell ticks; the long stage (moving twelve servers' workloads,
    # one planned restart each) gets more.
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The numbers the trace is computed from, served beside it."""

    old_servers: int
    old_cores_each: int
    old_rack_units_each: int
    old_cores_total: int
    old_rack_units_total: int
    new_cores: int
    new_rack_units: int
    core_headroom: int
    rack_units_freed: int
    # How many old servers fit by core count alone, for this old build and
    # for a denser one; the second is why Dell's ratio is not a core count.
    fit_by_cores_this_build: int
    fit_by_cores_dense_build: int
    dense_build_cores_each: int


class ConsolidateResponse(CamelModel):
    trace: list[ConsolidateState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    arithmetic: Arithmetic | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out jargon (E3.S, MRDIMM, BOSS, PERC, OCP, DLC, ...) on first use.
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


# --- After the consolidation: one server fails (app/scenarios.py) ----------

FaultPhase = Literal["running", "fault", "restart", "degraded", "repaired"]


class FaultState(ConsolidateState):
    """One step of a fault after the old row is gone. The ledger is the same
    one: a workload nobody is running is counted in ``workloads_stranded``."""

    phase: FaultPhase
    # Workloads not running anywhere. Equals ``workloads_stranded``.
    workloads_down: int = Field(ge=0)
    # Started again after the fault, from shared storage. Never a live move.
    unplanned_restarts: int = Field(ge=0)
    # Per R9825, the drawn (opened-up) one first: power, and workloads running.
    server_up: list[bool]
    server_workloads: list[int]
    # Memory, in GB. The survivor is the first server; with one R9825 there is
    # no survivor and both survivor figures are 0.
    memory_needed_gb: int = Field(ge=0)
    memory_on_survivor_gb: int = Field(ge=0)
    memory_used_on_survivor_gb: int = Field(ge=0)
    # What keeps the down workloads down, or "" when none is down.
    limited_by: Literal["", "no server", "memory"] = ""


class Scenario(CamelModel):
    """One selectable trace."""

    id: str
    name: str
    summary: str
    hero_field: str | None = None
    hero_label: str | None = None


class FaultResponse(CamelModel):
    trace: list[FaultState]
    scenario: str
    viz: Viz | None = None
    servers: int
    dimm_gb: int
    memory_per_workload_gb: int
    intro_title: str = ""
    intro: str = ""
