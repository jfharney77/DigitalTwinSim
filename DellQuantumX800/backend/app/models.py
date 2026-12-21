"""Data models for the Quantum-X800 InfiniBand fabric digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, fabricTbps, packetsSentWithoutCredit,
regionIds, ...), so the React frontend can consume responses directly. None
of the fields here camelize ambiguously (no embedded numbers/acronyms), so
no explicit aliases are needed — if you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The twist versus the SN6000 Ethernet-fabric twin: that fabric must *prove*
it is lossless — Ethernet drops by default, so Spectrum-X layers ECN, PFC,
and adaptive routing on top and the twin drives a congestion step to show
zero drops under stress. InfiniBand starts from the opposite premise:
**lossless by construction**. A sender may not transmit until the receiver
has granted buffer credits, so a packet is never sent without a place to
land — the failure mode is waiting, never losing. Three architectural
consequences shape this twin: a *centralized* subnet manager discovers the
fabric and installs every routing table before a byte moves (the fabric is
programmed, not converged); congestion appears as brief credit stalls, not
drops; and SHARP moves the all-reduce arithmetic into the switch ASICs, so
less data crosses the fabric while more useful work completes. This is the
fabric NVIDIA ships as Quantum-X800 and Dell delivers in IRSS racks — the
interconnect TACC's Horizon names.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "spine",     # Quantum-X800 spine switches — every leaf reaches every one
    "leaf",      # leaf (top-of-rack) switches — where the GPU racks attach
    "endpoint",  # the GPU racks themselves, as fabric endpoints (ConnectX-8)
    "manager",   # the subnet manager (UFM) — the fabric's centralized brain
    "optics",    # the cabling layer: OSFP transceivers and fibre
    "cooling",   # liquid cooling for the switch silicon
]

# The fabric's life, in order: a centrally-programmed bring-up, then a
# training step's collective — offloaded into the switches by SHARP — and
# the incast burst that credits absorb without loss.
FabricPhase = Literal[
    "off",         # racked and cabled, dark
    "power",       # switches energize; liquid loop takes their heat
    "discover",    # the subnet manager sweeps the fabric — one brain, whole map
    "routes",      # the SM computes and installs every forwarding table
    "credits",     # receivers grant buffer credits; losslessness switches on
    "ready",       # fabric idle and ready, no job traffic yet
    "collective",  # an all-reduce runs — every GPU exchanging gradients
    "sharp",       # SHARP moves the reduction into the switch ASICs
    "burst",       # incast: senders stall on credits — waiting, never losing
    "steady",      # the training loop's traffic pattern, sustained
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class FabricRegion(CamelModel):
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


class LinkClass(CamelModel):
    """The cable between two tiers of the map (DCI-250). The length is an
    estimate, not a surveyed run; it sets how many credits the link holds."""

    a: RegionKind
    b: RegionKind
    label: str
    length_m: float = Field(gt=0)
    basis: str = "estimate"


class FabricAnatomy(CamelModel):
    """The leaf/spine topology map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[FabricRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where traffic travels on the map (twinkit.flow); the rate is a trace field.
    flow_paths: list[FlowPath] = Field(default_factory=list)
    link_classes: list[LinkClass] = Field(default_factory=list)


class LinkState(CamelModel):
    """One drawn link's entry in the credit ledger at one step.

    **Illustrative, not measured.** The engine writes these values per phase
    from the topology and from the step's own totals so that the map can show
    where the credits are; no source publishes per-link utilisation or buffer
    occupancy for this fabric, and the legend under the map says so. Each drawn
    line stands for a bundle of cables, and the meter for the receive buffer of
    the ports at its lower end. ``a`` and ``b`` are single lower-case letters
    and ``load_percent`` / ``credit_fill`` camelize plainly (``loadPercent``,
    ``creditFill``); frontend/src/types.ts mirrors them.
    """

    # Region id of the upstream end (a spine or a leaf): the sender drawn.
    a: str
    # Region id of the downstream end (a leaf or an endpoint): the receiver.
    b: str
    # This link's utilisation, percent. Illustrative.
    load_percent: int = Field(ge=0, le=100)
    # Free receive buffer at b's port, advertised to a as credits: 1 is an
    # empty buffer (every credit free), 0 is a full one. Illustrative.
    credit_fill: float = Field(ge=0, le=1)
    # The sender at a holds data and has no credit to send it against. Only
    # ever true where credit_fill is 0, and only under the incast burst.
    waiting: bool = False


class CreditLoopConstant(CamelModel):
    label: str
    value: float
    unit: str
    basis: Literal["sourced", "physics", "estimate"]


class CreditLoopRow(CamelModel):
    """One cable length at full load (app/creditloop.py)."""

    length_m: float
    round_trip_ns: float
    # Share of the round trip that is processing and not cable.
    processing_percent: float
    # Credits the link must have outstanding to stay busy.
    in_flight_kib: float
    # The same as a share of the buffer; above 1 the buffer is too small.
    held_share: float
    # The most the link can carry, percent of line rate.
    ceiling_percent: float


class CreditLoopResponse(CamelModel):
    constants: list[CreditLoopConstant]
    rows: list[CreditLoopRow]
    note: str


# --- When SHARP pays, and who gets a tree (DCI-358, app/collective.py) --------

CollectiveAlgorithm = Literal["ring", "rhd", "sharp"]


class CollectiveConstant(CamelModel):
    label: str
    value: float
    unit: str
    basis: Literal["sourced", "assumption", "estimate"]
    # Where a sourced value was read, or why an estimate has this size.
    note: str


class CollectiveCost(CamelModel):
    """One all-reduce of ``bytes`` among ``p`` endpoints, three ways."""

    p: int
    bytes: int
    ring_us: float
    # None unless p is a power of two.
    rhd_us: float | None
    sharp_us: float
    # The cheaper of the two the endpoints can run by themselves.
    host: Literal["ring", "rhd"]
    chosen: CollectiveAlgorithm
    ring_over_sharp: float
    rhd_over_sharp: float | None
    # Best host algorithm over SHARP: what a tree is worth at this size.
    speedup: float
    # Payload reduced per second at one port.
    host_gbps: float
    sharp_gbps: float
    # Larger than one streaming-aggregation message (NVIDIA's limit).
    over_sat_max: bool


class CollectiveSweep(CamelModel):
    p: int
    rows: list[CollectiveCost]


class CollectiveLimit(CamelModel):
    """The two lemmas at one job size."""

    p: int
    hops: int
    tree_depth: int
    # Host time over SHARP time as the message grows without bound.
    limit_ratio: float
    # Message size at which latency equals the per-byte cost.
    ring_half_bytes: float
    rhd_half_bytes: float | None
    sharp_half_bytes: float


class TraceFit(CamelModel):
    """A job at which the model gives the trace's 2,900 / 1,600."""

    p: int
    against: Literal["ring", "rhd"]
    bytes: float
    # Ports in parallel needed for the model to reach the trace's Gb/s.
    ports: float


class TraceReading(CamelModel):
    host_gbps: int
    sharp_gbps: int
    ratio: float
    fits: list[TraceFit]
    # The reading the twin adopts, and what the model gives for it.
    endpoints: int
    bucket_bytes: int
    rails: int
    model_host_gbps: float
    model_sharp_gbps: float
    unit: str


class SharpJob(CamelModel):
    id: str
    endpoints: int
    bucket_bytes: int
    per_step: int
    footprint: list[str]
    saving_ms_per_step: float
    saving_per_slot_ms: float


class SharpAllocation(CamelModel):
    id: str
    title: str
    capacity: dict[str, int]
    jobs: list[SharpJob]
    chosen: list[str]
    saved_ms_per_step: float
    greedy_chosen: list[str]
    greedy_saved_ms: float
    ratio_chosen: list[str]
    ratio_saved_ms: float
    # The exact answer over the worse of the two rules, percent.
    gain_percent: float
    summary: str


class CollectiveResponse(CamelModel):
    constants: list[CollectiveConstant]
    unit: str
    table: list[CollectiveCost]
    sweeps: list[CollectiveSweep]
    limits: list[CollectiveLimit]
    trace: TraceReading
    allocations: list[SharpAllocation]
    capacity_note: str
    note: str


class FabricState(CamelModel):
    """One step of the fabric's life; pure data the renderer consumes.

    ``packets_sent_without_credit`` exists to be zero — and unlike a drop
    counter it is zero *by construction*: transmission without a granted
    credit is not an error the fabric catches, it is a thing the link layer
    cannot express. ``stall_micros_per_sec`` is the honest ledger of what
    losslessness costs instead: under incast, senders wait.
    """

    step: int
    phase: FabricPhase
    label: str
    description: str
    # Region ids in the fabric map lit up at this step.
    active_regions: list[str]
    # Aggregate traffic crossing the fabric, terabits per second.
    fabric_tbps: int
    # Utilization of the busiest link, percent.
    peak_link_percent: int = Field(ge=0, le=100)
    # Packets transmitted without a granted receiver credit. Always zero:
    # InfiniBand's link layer has no way to say it.
    packets_sent_without_credit: int = 0
    # Time senders spent waiting for credits, microseconds per second —
    # nonzero only under the incast burst. Waiting is the price of never
    # losing; an honest twin shows the bill.
    stall_micros_per_sec: int = 0
    # Effective all-reduce rate the job observes, gigabits per second.
    # Rises when SHARP does the arithmetic in-fabric even as raw
    # fabric_tbps falls — less data crossing, more work finishing.
    allreduce_gbps: int = 0
    # Illustrative wall-clock seconds since power was applied.
    elapsed_seconds: int
    # UI dwell ticks; long stages (central route computation) get more.
    cycle_cost: int = 1
    # The credit ledger, link by link (LinkState): illustrative per-link load
    # and free credits, empty until the ``credits`` phase arms the mechanism.
    # Optional and defaulted, so a response without it draws the plain mesh.
    link_states: list[LinkState] = Field(default_factory=list)


class FabricResponse(CamelModel):
    trace: list[FabricState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to InfiniBand;
    # spell out jargon (subnet manager, credit-based flow control, SHARP,
    # fat tree, OSFP, SuperNIC, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "144 ports of 800 Gb/s per Q3400 chassis"
    # Fabric regions this category slots into (ids from anatomy.py).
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


# --- Failure scenarios (TI-064) ---------------------------------------------
# A scenario's step is a fabric step plus what only a failure has. The extra
# fields live on a subclass so that the default trace serves exactly the bytes
# it served before (tests/test_trace_pin.py).

ScenarioPhase = Literal[
    "steady",        # the healthy training loop, where every scenario starts
    "sm-lost",       # the subnet manager is gone; nothing changes
    "link-down",     # a spine link dies; flows programmed over it wait
    "local-repair",  # the switches move traffic off it by themselves
    "port-waiting",  # a port returns and no manager can activate it
    "takeover",      # the standby declares the master dead and takes its place
    "sweep",         # the new master sweeps, computes and installs
    "repaired",      # routes avoid the dead link; the job runs again
    "stalled",       # no standby: the job stays hung
]


class Route(CamelModel):
    """One rack-to-rack flow in the installed forwarding tables: the leaf it
    leaves, the leaf it is bound for and the spine the tables send it over.
    Illustrative: twelve flows stand for the job's traffic."""

    src: str
    dst: str
    via: str


class ScenarioState(FabricState):
    phase: ScenarioPhase
    # False once the original subnet manager has died.
    manager_up: bool = True
    # A second subnet manager is installed (idle, or acting as master).
    standby_up: bool = True
    # Dead links as "upstream>downstream" region ids, as LinkState names them.
    dead_links: list[str] = Field(default_factory=list)
    # Rack-to-rack flows that cannot complete, out of twelve.
    flows_stranded: int = Field(default=0, ge=0)
    # Flows the switches are sending somewhere other than the table says.
    flows_detoured: int = Field(default=0, ge=0)
    # Region ids with a port that is up but not activated.
    inactive_ports: list[str] = Field(default_factory=list)
    routes: list[Route] = Field(default_factory=list)


class ScenarioResponse(CamelModel):
    trace: list[ScenarioState]
    viz: Viz | None = None


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str
    has_standby: bool
