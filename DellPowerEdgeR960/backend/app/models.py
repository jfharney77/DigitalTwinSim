"""Data models for the PowerEdge R960 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, memoryOnlineGb, localPer10k, ...), so
the React frontend can consume responses directly. Two fields carry a digit
group that camelizes awkwardly and are pinned with explicit aliases; check
frontend/src/types.ts by hand if you add another.

The subject is the Dell PowerEdge R960: a 4U rack server with four 4th
Generation Intel Xeon Scalable processors and 64 DDR5 slots, 16 TB at most.
The twin does not trace a consolidation or a failure. It traces placement:
one large in-memory database is loaded and queried twice, once with its pages
striped over all four sockets and once with each thread's data on the thread's
own socket, and then one socket is taken out and a quarter of the memory goes
with it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",       # the front drive bay and the boot module
    "cooling",       # six sets of fans
    "cpu",           # four processor sockets
    "memory",        # eight banks of eight DDR5 slots
    "interconnect",  # the socket-to-socket links (topology to confirm)
    "pcie",          # twelve PCIe Gen5 slots and the network card slots
    "management",    # iDRAC9
    "power",         # four power supply bays
]

# Trace phases, in order.
PlacementPhase = Literal[
    "standby",      # AC applied; only the management controller is awake
    "post",         # four processors come out of reset
    "train",        # 64 DIMMs are trained (the long stage)
    "boot",         # the operating system sees four NUMA nodes
    "load",         # the database loads, pages striped over every socket
    "interleaved",  # queries with interleaved memory
    "reload",       # the database restarts with NUMA-aware placement
    "numa-aware",   # the same queries, each thread beside its data
    "service",      # socket 4 offline: a quarter of the memory goes with it
    "restored",     # four sockets again
]

Policy = Literal["none", "interleaved", "numa-aware"]
Limiter = Literal["none", "channels", "interconnect"]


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
    # Which processor socket the region belongs to (1 to 4); 0 for shared
    # parts. A memory bank is wired to exactly one socket.
    socket: int = 0
    # Memory banks only: how many DIMM slots the bank holds and over how many
    # channels, so the renderer can draw two slots per channel from data.
    slots: int = 0
    channels: int = 0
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


class PlacementState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: PlacementPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # Where the database's pages are.
    policy: Policy
    # True on the steps where queries are running and the access counters
    # below describe them.
    querying: bool
    sockets_online: int = Field(ge=0)
    cores_online: int = Field(ge=0)
    dimms_trained: int = Field(ge=0)
    # The memory ledger, in GB. used + free + not_online == installed on
    # every step; online = used + free = sockets with trained memory x 4,096.
    memory_installed_gb: int = Field(ge=0)
    memory_online_gb: int = Field(ge=0)
    memory_used_gb: int = Field(ge=0)
    memory_free_gb: int = Field(ge=0)
    memory_not_online_gb: int = Field(ge=0)
    # Database GB resident on each NUMA node, node 1 first.
    node_used_gb: list[int]
    database_gb: int = Field(ge=0)
    # The access ledger: of every 10,000 memory accesses a thread makes, how
    # many land on its own socket. local + remote == accesses; all three are
    # zero while no query runs.
    accesses_per_10k: int = Field(ge=0, alias="accessesPer10k")
    local_per_10k: int = Field(ge=0, alias="localPer10k")
    remote_per_10k: int = Field(ge=0, alias="remotePer10k")
    # Average access latency as a multiple of a local access (illustrative
    # ratio); zero while no query runs.
    latency_multiple: float = Field(ge=0)
    # Memory traffic one socket's threads can sustain, GB/s, and what stops
    # it going higher. Zero and "none" while no query runs.
    bandwidth_per_socket_gbs: float = Field(ge=0)
    bandwidth_limiter: Limiter
    # The busiest socket-to-socket path, per thousand of its (illustrative)
    # capacity, each way; remote traffic is split evenly over the other
    # sockets, so every live path reads the same. 0 while no query runs.
    link_util_permille: int = Field(default=0, ge=0, le=1000)
    # The traffic per socket at which those paths would be full,
    # ``C * (n - 1) / (1 - p)``, GB/s to 0.1. 0 while no query runs.
    link_ceiling_gbs: float = Field(default=0, ge=0)
    # UI dwell ticks. Memory training is the longest; Dell publishes no
    # duration for it and the twin states none.
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The numbers the trace is computed from, served beside it."""

    sockets: int
    cores_per_socket: int
    dimm_slots: int
    dimms_per_socket: int
    channels_per_socket: int
    dimms_per_channel: int
    dimm_gb: int
    memory_total_gb: int
    memory_per_socket_gb: int
    speed_one_per_channel_mts: int
    speed_two_per_channel_mts: int
    # 8 channels x speed x 8 bytes, at the speed the full build runs at.
    peak_gbs_per_socket: float
    peak_gbs_system: float
    # The same sum at 4800 MT/s, which needs one DIMM per channel.
    peak_gbs_per_socket_one_per_channel: float
    upi_links_per_processor_max: int
    # Illustrative model inputs.
    remote_latency_ratio: float
    link_capacity_gbs: float
    shared_percent: int
    database_gb: int
    # The worked defaults the tests pin.
    interleaved_local_percent: float
    interleaved_latency_multiple: float
    interleaved_bandwidth_gbs: float
    aware_local_percent: float
    aware_latency_multiple: float
    aware_bandwidth_gbs: float


class PlacementResponse(CamelModel):
    trace: list[PlacementState]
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
    # spell out jargon (RDIMM, UPI, NUMA, BOSS, PERC, OCP, DLC, ...) on first use.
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
