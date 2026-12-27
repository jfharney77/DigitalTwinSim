"""Data models for the NVIDIA ConnectX-8 SuperNIC digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, hostMemoryCopies,
kernelCrossingsPerMessage, ...), so the React frontend can consume responses
directly. No field here camelizes ambiguously (no embedded digits or
acronyms); check frontend/src/types.ts by hand if you add one that might
(see CLAUDE.md's cross-cutting gotcha).

The subject is a network adapter, so the map is not a board: it is the path
one buffer takes between two GPU servers. The one idea is **the kernel
leaves the data path**. With RDMA (remote direct memory access) and
GPUDirect RDMA, the operating-system kernel sets a connection up — it pins
and registers the memory and builds the queue pair — and then steps aside:
the bytes go from one machine's GPU memory to the other's without a system
call per message and without being written into either host's RAM. The hero
counters ``hostMemoryCopies`` and ``kernelCrossingsPerMessage`` exist to be
zero, and are computed from the drawn path, beside a socket counterfactual
computed from the same map.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "application",  # the user-space process that asks for the transfer
    "kernelstack",  # the kernel's TCP/IP stack and its socket buffers
    "hostmemory",   # system RAM: where a socket transfer stages the bytes
    "control",      # the kernel's RDMA control path: registration, queue pairs
    "gpumemory",    # GPU memory holding the tensor (source) or receiving it
    "pcie",         # the PCIe link between the GPU and the adapter
    "nic",          # the ConnectX-8 SuperNIC
    "link",         # the 800 Gb/s link between the two adapters
]

PathKind = Literal["rdma", "socket"]

# Phases, in order. The kernel is busy in open, register, connect and
# teardown, and absent from armed through reuse.
TransferPhase = Literal[
    "idle",      # two servers, a tensor in one GPU's memory, nothing set up
    "open",      # device opened; protection domain, completion queue, queue pair
    "register",  # memory pinned and registered with the adapter (the long stage)
    "connect",   # queue pair walked to ready-to-send; keys exchanged
    "armed",     # queues mapped into user space; the kernel's last call is made
    "transfer",  # the tensor crosses: GPU memory to GPU memory
    "complete",  # completions polled from user space
    "reuse",     # a second tensor over the same registration: no setup at all
    "teardown",  # the kernel returns to unpin and free
]

QueuePairState = Literal["none", "reset", "init", "rtr", "rts"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PathRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class DataPath(CamelModel):
    """A route the payload's bytes take across the map, as an ordered list of
    region ids. The engine counts copies and kernel crossings from these, and
    the frontend draws them, so both the claim and the picture are the same
    data."""

    id: str
    kind: PathKind
    label: str
    region_ids: list[str]
    description: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class PathAnatomy(CamelModel):
    """Two servers and the link between them. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PathRegion]
    paths: list[DataPath]
    # Where the payload moves on the map and which trace field says how
    # fast (twinkit.flow); drawn by the shared FlowLayer.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class TransferState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: TransferPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # Times each payload byte is written into host RAM (a user buffer or a
    # kernel socket buffer) on its way across. Computed from the RDMA path
    # on the map. Exists to be zero.
    host_memory_copies: int = Field(ge=0, le=0)
    # System calls the applications make per message while data moves.
    # Computed from the RDMA path. Exists to be zero.
    kernel_crossings_per_message: int = Field(ge=0, le=0)
    # Kernel calls made on the control path so far, both servers together:
    # the kernel's real work. Grows during setup and teardown, and is flat
    # while data moves.
    control_path_kernel_calls: int
    # GPU memory pinned and registered with the adapter, per server.
    pinned_gb: int
    queue_pair_state: QueuePairState
    # The payload ledger: messages completed and gigabytes that have arrived
    # in the far GPU's memory. Delivered is exactly messages x message size.
    messages_completed: int
    payload_delivered_gb: int
    # Payload rate on the link while data moves, Gb/s; zero otherwise.
    link_gbps: int
    # The same transfer over a TCP socket, counted from the socket path on
    # the same map. Per message while data moves (zero when none is moving),
    # then as running totals.
    cf_host_memory_copies: int
    cf_kernel_crossings_per_message: int
    cf_host_bytes_written_gb: int
    cf_kernel_crossings: int
    # Illustrative milliseconds since the application began.
    elapsed_ms: int
    # UI dwell ticks; the long stage (registration) gets more.
    cycle_cost: int = 1


class PathModel(CamelModel):
    """The arithmetic the trace is computed from, published so the UI can
    show both paths' counts without re-deriving them."""

    tensor_gb: int
    message_gb: int
    link_gbps: int
    rdma_host_memory_copies: int
    rdma_kernel_crossings_per_message: int
    socket_host_memory_copies: int
    socket_kernel_crossings_per_message: int
    setup_ms: int
    transfer_ms: int
    socket_transfer_ms: int


class CacheInputs(CamelModel):
    """The registration-cache question (``app/regcache.py``). The buffer mix
    is illustrative: equal buffers with Zipf popularity."""

    buffers: int = Field(192, ge=1, le=1024)
    alpha: float = Field(0.8, ge=0, le=2)
    # Buffers the cache holds; at or above ``buffers`` the pool is pinned once.
    cache: int = Field(64, ge=0, le=1024)
    message_gb: float = camel("messageGb", default=1.0, ge=0.1, le=4)
    pipelined: bool = False


class CacheRow(CamelModel):
    cache_buffers: int = camel("cacheBuffers")
    hit_rate: float = camel("hitRate")
    per_message_ms: float = camel("perMessageMs")
    link_share: float = camel("linkShare")
    link_gbps: int = camel("linkGbps")
    pipelined_ms: float = camel("pipelinedMs")
    pipelined_share: float = camel("pipelinedShare")


class CachePlan(CamelModel):
    inputs: CacheInputs
    strategy: Literal[
        "pin-per-message", "cache", "pipelining", "cache-and-pipelining",
        "register-once",
    ]
    strategy_label: str = camel("strategyLabel")
    hit_rate: float = camel("hitRate")
    per_message_ms: float = camel("perMessageMs")
    link_share: float = camel("linkShare")
    link_gbps: int = camel("linkGbps")
    pool_gb: float = camel("poolGb")
    register_ms: int = camel("registerMs")
    transfer_ms: float = camel("transferMs")
    hidden_from_gb: float = camel("hiddenFromGb")
    break_even_gb: float = camel("breakEvenGb")
    table: list[CacheRow]
    title: str
    explanation: str
    basis: str


PayloadBytes = Literal[0, 128, 256, 512]


class PathInputs(CamelModel):
    """The links of the two servers (``app/pcie.py``). ``payload_bytes`` 0
    leaves packet headers out."""

    adapter_a: Literal["gen4", "gen5", "gen6", "gen5-aux"] = "gen6"
    gpu_a: Literal["gen4", "gen5", "gen6"] = "gen5"
    adapter_b: Literal["gen4", "gen5", "gen6", "gen5-aux"] = "gen6"
    gpu_b: Literal["gen4", "gen5", "gen6"] = "gen5"
    payload_bytes: PayloadBytes = 0


class PathHop(CamelModel):
    id: str
    label: str
    gbps: float
    # True when this hop is the slowest on the path.
    limiting: bool
    # For the drawing (DCI-359): what the hop is and the link it runs on.
    role: str = ""
    link: str = ""


class PathRow(CamelModel):
    adapter: str
    gpu: str
    adapter_label: str
    gpu_label: str
    path_gbps: float
    transfer_ms: int


class PathPlan(CamelModel):
    inputs: PathInputs
    hops: list[PathHop]
    path_gbps: float
    transfer_ms: int
    tensor_gb: int
    port_gbps: int
    port_ms: int
    # The path's ceiling as a share of the port's rate, in percent (DCI-359).
    line_rate_used_percent: int = 100
    gen_four_gbps: float = 0.0
    gen_five_gbps: float
    gen_six_gbps: float
    # With an auxiliary card only: the adapters' links taken together.
    both_links_gbps: float | None = None
    table: list[PathRow]
    title: str
    explanation: str
    aux_note: str
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class TransferResponse(CamelModel):
    trace: list[TransferState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    arithmetic: PathModel | None = None
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the transfer or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class RefusedTransferState(TransferState):
    """One step of the registration-fails trace: a transfer state plus what
    the refusal adds."""

    # Regions the adapter was refused: drawn in the error colour.
    failed_regions: list[str] = Field(default_factory=list)
    registration_refused: bool = False
    # What the application asked to pin, and what the GPU would allow.
    requested_gb: int = Field(ge=0)
    pinnable_gb: int = Field(ge=0)
    # Times the payload was moved by another path without the application
    # choosing it. Exists to be zero.
    silent_fallbacks: int = Field(ge=0, le=0)


class ScenarioTransferResponse(TransferResponse):
    """``GET /api/transfer?scenario=<id>``: the same shape, plus which
    scenario, with the failure states."""

    scenario: ScenarioInfo
    trace: list[RefusedTransferState]  # type: ignore[assignment]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out the vocabulary (RDMA, queue pair, GPUDirect, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category lives in (ids from anatomy.py).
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
