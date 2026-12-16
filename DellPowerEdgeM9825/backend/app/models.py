"""Data models for the PowerEdge M9825 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, itWatts, liquidWatts, airWatts,
shelfCapacityWatts, coresOnline, ...), so the React frontend can consume
responses directly. None of the fields here camelize ambiguously (no
embedded numbers or acronyms), so no explicit aliases are needed. If you add
one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The subject is Dell's liquid-cooled, CPU-only compute sled on 6th Gen AMD
EPYC processors for the IR7000 rack (announced May 19, 2026; Dell says
available in the second half of 2026). Its one idea is density without
GPUs: the number that matters is cores per rack, and a core is only online
if the rack can pay for it twice, in watts from the power shelves and in
coolant through the cold plates. So the trace carries ``cores_online`` and
``cores_supported`` (what the rack's slots, shelves and coolant flow can
carry), and a heat ledger that closes exactly on every step:
``liquid_watts + air_watts == it_watts``. Unlike the GPU racks in this
repo, the liquid term here is CPU heat and nothing else.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",        # 6th Gen AMD EPYC processors, two per sled, under cold plates
    "memory",     # each sled's DDR5 memory, in the air lane
    "io",         # each sled's network card, boot drives and iDRAC, in the air lane
    "coldplate",  # the cold-plate branch under each enclosure's CPUs
    "manifold",   # rack supply and return manifolds
    "door",       # the rack's rear-door heat exchanger: where air-side heat goes
    "cdu",        # coolant distribution: pumps and the liquid-to-liquid exchanger
    "facility",   # facility water, where the heat finally leaves
    "power",      # the rack's power shelves and busbar
    "management", # rack management
]

# Heat-producing kinds: the electronics whose dissipation the heat ledger
# counts. Kinds in LIQUID_KINDS sit on a cold-plate branch and their heat
# goes to liquid; the rest sit in the air lane and their heat goes to the
# rear door (tests/test_anatomy.py pins both placements).
HEAT_KINDS: frozenset[str] = frozenset({"cpu", "memory", "io"})
LIQUID_KINDS: frozenset[str] = frozenset({"cpu"})

# Bring-up phases, in order.
PowerOnPhase = Literal[
    "off",      # racked and plumbed, dry and dark
    "fill",     # the loop fills, degasses, and pumps start
    "verify",   # every branch checked for leaks and flow
    "power",    # shelves energize the busbar, every iDRAC wakes on standby
    "wave",     # sleds are released for power in two waves
    "post",     # firmware and DDR5 memory training on every node: the long stage
    "boot",     # operating systems boot: the cores come online
    "fabric",   # network cards link up to the cluster fabric
    "load",     # a job ramps every core to full load
    "steady",   # steady state: both budgets still cover every core
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class RackRegion(CamelModel):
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


class RackAnatomy(CamelModel):
    """The rack elevation, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[RackRegion]
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (twinkit.flow). Optional: empty draws the map
    # exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the rack bring-up; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the rack anatomy lit up at this step.
    active_regions: list[str]
    # Electrical load of the compute sleds, in watts (illustrative).
    it_watts: int = Field(ge=0)
    # Heat carried away by the cold plates: CPU heat, and only CPU heat.
    liquid_watts: int = Field(ge=0)
    # Heat left in air (memory, I/O, standby), carried to the rear door.
    # liquid_watts + air_watts == it_watts, exactly, on every step.
    air_watts: int = Field(ge=0)
    # What the energized power shelves can deliver with one shelf held in
    # reserve (N+1), in watts. Zero until the shelves are on.
    shelf_capacity_watts: int = Field(ge=0)
    # shelf_capacity_watts - it_watts. Never negative: the rack never draws
    # what its shelves cannot deliver.
    shelf_headroom_watts: int = Field(ge=0)
    # Coolant flow through the rack's cold-plate branches, litres per minute.
    flow_lpm: int = Field(ge=0)
    # Return-minus-supply coolant temperature, deg C, from Q = m_dot * cp * dT
    # on the cold-plate heat only (illustrative PG25-class coolant).
    coolant_rise_c: float = Field(ge=0)
    # Processor sockets with power applied: 0, 72, then 144 (two waves).
    sockets_powered: int = Field(ge=0)
    # Cores an operating system can schedule work on: the hero counter.
    cores_online: int = Field(ge=0)
    # Cores the rack can pay for right now: the least of what its slots,
    # its usable shelf watts and its coolant flow can carry.
    cores_supported: int = Field(ge=0)
    # True once the network cards have linked to the cluster fabric.
    fabric_up: bool = False
    # Illustrative wall-clock seconds since the loop began to fill.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (memory training) gets the most.
    cycle_cost: int = 1


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class MarginRow(CamelModel):
    """One limit on the rack at one setting (DCI-204, ``margins.py``)."""

    id: Literal["slots", "power", "coolant", "air"]
    label: str
    nodes: int
    capacity_watts: int | None = None
    demand_watts: int | None = None
    # Capacity over the demand of every slot filled, minus one, in percent.
    margin_percent: float | None = None
    binds_above_socket_watts: float | None = None
    binds_below_flow_lpm: float | None = Field(default=None, alias="bindsBelowFlowLpm")
    binding: bool = False
    # False for a limit ``cores_supported`` does not count.
    counted: bool = True
    source: SourceLink | None = None


class MarginResponse(CamelModel):
    socket_watts: int
    flow_lpm: int = Field(alias="flowLpm")
    shelves_on: int
    rows: list[MarginRow]
    binding: Literal["slots", "power", "coolant"]
    cores_supported: int
    coolant_rise_c: float = Field(alias="coolantRiseC")
    max_coolant_rise_c: float = Field(alias="maxCoolantRiseC")


class ShelfLossRow(CamelModel):
    shelves_on: int
    nodes_reserve_held: int
    cores_reserve_held: int
    nodes_reserve_spent: int
    cores_reserve_spent: int


class MarginRequest(CamelModel):
    socket_watts: int = Field(default=550, ge=400, le=700)
    flow_lpm: int = Field(default=120, ge=60, le=160, alias="flowLpm")
    shelves_on: int = Field(default=5, ge=3, le=5)


class MarginsPage(CamelModel):
    current: MarginResponse
    socket_sweep: list[MarginResponse]
    shelf_loss: list[ShelfLossRow]
    notes: list[str]


class PackingRow(CamelModel):
    """One placement of the same work across the rack (TI-078, ``packing.py``)."""

    id: Literal["spread", "packed-idle", "packed-off", "idle"]
    label: str
    nodes_on: int
    nodes_off: int
    it_watts: int
    liquid_watts: int
    air_watts: int
    percent_of_full: float
    coolant_rise_c: float = Field(alias="coolantRiseC")
    cores_ready: int
    # Minutes to get the powered-off cores back; 0 when nothing is off.
    restore_minutes: int


class PackingResponse(CamelModel):
    busy: float
    rows: list[PackingRow]
    full_watts: int
    idle_watts: int
    idle_percent: float
    # Packed-idle minus packed-off.
    saving_watts: int


class PackingRequest(CamelModel):
    busy: float = Field(default=0.5, ge=0, le=1)


class PackingPage(CamelModel):
    current: PackingResponse
    notes: list[str]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to dense liquid-cooled
    # compute; spell out Dell and AMD jargon (OU, CDU, DLC, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Rack regions this category slots into (ids from anatomy.py).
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
