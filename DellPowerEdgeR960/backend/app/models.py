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


# --- A power cap across four sockets (DCI-253) ------------------------------
# Served on its own route, GET /api/cap. Nothing above this line changed, and
# the placement trace still states no wattage: every watt below is the twin's
# estimate and is tagged so.

CapPolicy = Literal["even", "by-load"]
CapLoad = Literal["even", "hot-shard"]
CapPlacement = Literal["interleaved", "numa-aware"]


class CapAssumption(CamelModel):
    """One constant the cap model rests on. ``tag`` is ``estimate`` for a
    figure nobody publishes and ``twin`` for one derived from this twin's own
    illustrative placement figures."""

    symbol: str
    name: str
    value: float
    unit: str
    tag: Literal["estimate", "twin"]
    note: str


class SocketCap(CamelModel):
    socket: int
    load_share: float
    clock_fraction: float
    watts: float
    #: Queries a second, where 1 is one socket at full clock, NUMA-aware.
    rate: float
    #: ``rate / load_share``.
    service: float
    at_floor: bool


class CapState(CamelModel):
    """One cap, one policy, one workload. ``label`` and ``description`` are
    filled on the six worked steps and empty on grid rows."""

    cap_watts: int
    policy: CapPolicy
    placement: CapPlacement
    load: CapLoad
    sockets: list[SocketCap]
    #: The pace of the mix: the smallest ``service`` over the sockets.
    service_level: float
    #: ``service_level`` as a share of the same workload with no cap.
    service_of_uncapped: float
    watts_used: float
    watts_unused: float
    #: What splitting by load gains over the even split at this cap and
    #: workload, from unrounded service levels. The same on both policies' rows.
    by_load_gain_percent: float
    label: str = ""
    description: str = ""


class CapEvenRow(CamelModel):
    cap_watts: int
    clock_fraction: float
    aware_rate: float
    interleaved_rate: float
    interleaved_of_own_full: float


class CapHotRow(CamelModel):
    cap_watts: int
    even_service: float
    by_load_service: float
    by_load_watts: list[float]
    by_load_watts_used: float
    gain_percent: float


class CapSensitivityRow(CamelModel):
    """With ``D / P_s`` at ``dynamic_to_static`` and a full socket still at
    the same watts: what the cut costs at this twin's compute share, and the
    compute share at which the cost crosses each line (``None`` when no share
    in the swept range does)."""

    dynamic_to_static: float
    clock_fraction: float
    cost_percent: float
    compute_share_at_five_percent: float | None
    compute_share_at_fifteen_percent: float | None


class CapSensitivity(CamelModel):
    from_watts: int
    to_watts: int
    cut_percent: float
    compute_share_low: float
    compute_share_high: float
    #: Cost of the cut over the swept compute shares at this twin's D / P_s.
    cost_percent_low: float
    cost_percent_high: float
    rows: list[CapSensitivityRow]


class CapResponse(CamelModel):
    intro_title: str
    intro: str
    assumptions: list[CapAssumption]
    caveats: list[str]
    full_watts: int
    floor_watts: float
    #: The smallest cap at which the by-load split still gives the hot-shard
    #: mix its uncapped service.
    hold_watts: float
    steps: list[CapState]
    grid: list[CapState]
    even_table: list[CapEvenRow]
    hot_table: list[CapHotRow]
    sensitivity: CapSensitivity
