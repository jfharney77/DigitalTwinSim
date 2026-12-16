"""Data models for the PowerEdge R9810 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, socketsOnline, crossSocketAccessesM,
cfCrossSocketPercent, ...), so the React frontend can consume responses
directly. None of the fields here camelize ambiguously (no digits, no
acronyms mid-name), so no explicit aliases are needed. If you add one that
does, pin it with ``Field(alias=...)`` and check frontend/src/types.ts by
hand (see CLAUDE.md).

The subject is the Dell PowerEdge R9810: a 2U rack server with ONE processor
socket, announced in May 2026 for Intel's next server processor (codename
Diamond Rapids) and, by Dell's own availability line, not on sale until
2027. The twin's idea is the socket count. A two-socket server joins its
processors with a link, gives each its own memory, and so hands the operating
system two NUMA (non-uniform memory access) nodes to manage. Here the second
socket is not left empty; it does not exist. The trace therefore carries two
ledgers side by side: this machine, and a two-socket counterfactual with the
same total cores running the same workload, so the crossings a second socket
would cause can be counted and shown beside a zero that is computed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # the front drive bay and its backplane
    "cooling",     # the fan wall
    "cpu",         # the one processor socket
    "memory",      # four banks of four memory channels, all on that socket
    "riser",       # PCIe risers at the rear
    "network",     # an OCP NIC 3.0 card
    "boot",        # a BOSS-class mirrored boot module
    "management",  # the iDRAC management controller
    "power",       # two hot-swap power supplies in the rear corners
]

# Phases, in order. The first half is a power-on; the second half is what the
# power-on is for: the firmware tells the operating system what shape the
# machine is, and a workload is placed on it and run.
PlacementPhase = Literal[
    "off",        # racked, no AC
    "standby",    # AC applied: the management controller wakes on standby power
    "poweron",    # main rails up: one processor leaves reset, fans spin
    "train",      # memory training, 16 channels on one socket (the long stage)
    "enumerate",  # PCIe enumeration: every lane roots at the one socket
    "topology",   # firmware publishes the machine's shape: 1 socket, 1 NUMA node
    "boot",       # the operating system boots and reads that shape
    "place",      # a workload's threads and memory are placed
    "run",        # the workload runs: no access crosses a socket
    "steady",     # the scheduler moves threads about; still nothing to cross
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


class PlacementState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PlacementPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]

    # --- this machine ---------------------------------------------------
    # Processor sockets out of reset: 0, then 1, and never 2.
    sockets_online: int = Field(ge=0, le=1)
    # Links between processor sockets. Computed from the socket count
    # (pairs of sockets x links per pair); with one socket there is no pair.
    inter_socket_links: int = Field(ge=0)
    # Memory channels trained, 0 then all 16, every one on the same socket.
    channels_trained: int = Field(ge=0)
    memory_gb_online: int = Field(ge=0)
    # NUMA nodes the firmware has described to the operating system.
    numa_nodes: int = Field(ge=0)
    cores_online: int = Field(ge=0)
    threads_placed: int = Field(ge=0)
    memory_allocated_gb: int = Field(ge=0)
    # Memory accesses per second by the workload, in millions (illustrative).
    memory_accesses_m: int = Field(ge=0)
    # Of those, the ones whose thread and page sit on different sockets.
    # The hero counter: computed by the placement model, and zero because
    # the model has one socket to place things on.
    cross_socket_accesses_m: int = Field(ge=0)

    # --- the two-socket counterfactual ------------------------------------
    # The same workload placed by the same model on a two-socket machine
    # with the same total cores and memory. Not a Dell product: a yardstick.
    cf_sockets: int = Field(ge=0)
    cf_inter_socket_links: int = Field(ge=0)
    cf_numa_nodes: int = Field(ge=0)
    cf_cross_socket_accesses_m: int = Field(ge=0)
    cf_cross_socket_percent: int = Field(ge=0, le=100)

    # Illustrative DC watts, fan duty and wall-clock seconds since AC.
    power_watts: int = Field(ge=0)
    fan_percent: int = Field(ge=0, le=100)
    elapsed_seconds: int
    # UI dwell ticks; the long stage (memory training) gets more.
    cycle_cost: int = 1


class PlacementResponse(CamelModel):
    trace: list[PlacementState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# --- sub-NUMA clustering (DCI-219) ----------------------------------------


class SncState(CamelModel):
    """One step of the trace under one sub-NUMA clustering mode."""

    step: int
    phase: PlacementPhase
    # NUMA nodes described to the operating system: the domain count once
    # the firmware has described the machine, 0 before.
    numa_nodes: int = Field(ge=0)
    # Each domain's share of the database, GB, domain 1 first; empty until
    # the workload is placed.
    domain_used_gb: list[int]
    memory_accesses_m: int = Field(ge=0)
    # Still the hero counter, and still zero: there is one socket.
    cross_socket_accesses_m: int = Field(ge=0)
    # Accesses whose thread and page sit in different domains of the one
    # socket; null with SNC off, where there is only one domain.
    cross_domain_accesses_m: int | None = None
    cross_domain_percent: float | None = None
    # Mean access latency as a multiple of a near-domain access, with SNC in
    # this mode and with SNC off on the same split of the die. Both 0 while
    # nothing runs; both null with SNC off.
    mean_latency_multiple: float | None = None
    snc_off_latency_multiple: float | None = None


class SncWhatIf(CamelModel):
    """The latency at every slider position, so the browser does no sums."""

    far_ratio_percents: list[int]
    migrated_percents: list[int]
    # [far ratio][migrated share], SNC on.
    mean_latency: list[list[float]]
    # [far ratio], SNC off on the same split.
    snc_off_latency: list[float]
    # [migrated share]: the percent of accesses that cross a domain.
    cross_domain_percent: list[float]


class SncMode(CamelModel):
    id: Literal["off", "snc2", "snc4"]
    label: str
    domains: int = Field(ge=1)
    cores_per_domain: int
    channels_per_domain: int
    memory_per_domain_gb: int
    threads_per_domain: int
    bandwidth_per_domain_gbs: float
    total_bandwidth_gbs: float
    # The migrated share at which SNC on and off tie, (k - 1) / k, percent.
    break_even_percent: float | None = None
    capacity_warning: str = ""
    trace: list[SncState]
    what_if: SncWhatIf | None = None


class SncResponse(CamelModel):
    modes: list[SncMode]
    far_ratio_percent: int
    migrated_percent: int
    note: str


# --- what the zero is worth (TI-115) -----------------------------------------


class YardstickPreset(CamelModel):
    id: str
    label: str
    # An estimate of the fraction of accesses going to shared data.
    shared_percent: int = Field(ge=0, le=100)
    summary: str


class YardstickResponse(CamelModel):
    """Cross-socket share at every slider position, so the browser does no
    sums. Both grids are indexed [migrated share][shared share]."""

    shared_percents: list[int]
    migrated_percents: list[int]
    one_socket_percent: list[list[float]]
    two_socket_percent: list[list[float]]
    default_shared_percent: int
    default_migrated_percent: int
    presets: list[YardstickPreset]
    pinning: str
    note: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out jargon (NUMA, MRDIMM, OCP, BOSS, ...) on first use.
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
