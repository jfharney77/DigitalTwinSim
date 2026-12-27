"""Data models for the PowerSwitch SN6000 AI-fabric digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, fabricTbps, droppedPackets,
regionIds, ...), so the React frontend can consume responses directly. None
of the fields here camelize ambiguously (no embedded numbers/acronyms), so
no explicit aliases are needed — if you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The twist versus the E3200 campus-switch twin: that twin is one 1RU box
booting a network OS. This one is a **fabric** — a leaf/spine topology of
NVIDIA Spectrum-6-based PowerSwitch SN6000 switches (800 Gb/s ports, up to
409.6 Tb/s of switching capacity, liquid cooling and co-packaged optics
options) joining GPU racks into one training cluster. The XE9712 twin's
NVLink domain stops at the rack wall; this is what carries traffic past it.

The subject is therefore a *property*, not a box: an AI fabric's whole
reason for existing is that it does not drop packets under the brutal
many-to-one bursts that collective operations produce. ``dropped_packets``
is on every state and is zero on every step — enforced in
``tests/test_engine.py``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "spine",      # spine switches — every leaf connects to every one of them
    "leaf",       # leaf (top-of-rack) switches — where the GPU racks attach
    "endpoint",   # the GPU racks themselves, as fabric endpoints
    "optics",     # the optics layer: transceivers or co-packaged optics
    "telemetry",  # the congestion-control and telemetry engine
    "cooling",    # liquid cooling for the switch silicon
    "management", # fabric management / network OS control plane
]

# The fabric's life, in order: bring-up, then a training step's collective
# and the congestion it provokes.
FabricPhase = Literal[
    "off",         # racked and cabled, dark
    "power",       # switches power on, network OS boots
    "linktrain",   # every leaf-to-spine and leaf-to-endpoint link trains
    "topology",    # routing converges; the leaf/spine fabric becomes one fabric
    "ready",       # fabric idle and ready, no job traffic yet
    "collective",  # an all-reduce runs — every GPU exchanging gradients at once
    "congestion",  # many-to-one flows converge on one spine link; buffers fill
    "reroute",     # remote congestion news reaches adaptive routing; it clears
    "steady",      # the training loop's traffic pattern, sustained
    # --- the gray-link failure scenario (app/scenarios.py). Additive: the
    # happy-path trace never enters these, and its tests pin that.
    "degrade",     # one leaf-spine optic starts erring; FEC hides all of it
    "blind",       # errors outrun FEC; the link stays UP; the job slows
    "telemetry",   # per-link error counters name the port
    "steer",       # routing is withdrawn from the sick link; it stays up
    "drain",       # the operator shuts the port down on purpose (admin-down)
    "replace",     # the optic is swapped and the link retrains
    "restored",    # eight clean uplinks again
    # --- the pause-storm scenario (app/scenarios.py), TI-061. It starts at
    # "steady" and ends at "restored" (or at "stopped" with the watchdog off).
    "hang",        # one NIC stops taking data and sends only pause
    "fill",        # the queue for that port fills
    "leafpause",   # its leaf pauses the spines
    "spinepause",  # the spines pause the other leaves
    "stopped",     # every drawn link is paused; nothing moves
    "watchdog",    # the switch discards the hung port's packets
    "isolated",    # that one port stays cut off; the rest carries on
]

# What the switch reports for the sick link's operational state. "up" on the
# blind steps is the whole point of the scenario.
LinkStatus = Literal["up", "admin-down", "training"]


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
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (future_enhancements/11). Optional: empty draws
    # the map exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class PausedLink(CamelModel):
    """One drawn link held by pause. ``paused_by`` is the end that sent the
    pause (the other end may not transmit); ``hop`` counts the spread outward
    from the hung NIC, so 0 is the first link to stop."""

    link: str       # "<leaf id>:<spine or endpoint id>"
    paused_by: str  # a region id
    hop: int


# Pause-storm fields. They are left off the wire at their defaults, so the
# healthy and gray-link answers are byte for byte what they were.
_STORM_FIELDS = (
    "paused_links", "victim_endpoints", "watchdog_dropped", "links_up",
    "isolated_port", "since_hang_ms",
)


class FabricState(CamelModel):
    """One step of the fabric's life; pure data the renderer consumes.

    ``dropped_packets`` exists to be zero. A lossless fabric is the whole
    product claim, so the field is carried explicitly on every state and
    asserted zero in the tests — including at peak congestion, where a
    conventional Ethernet fabric would be discarding frames.
    """

    step: int
    phase: FabricPhase
    label: str
    description: str
    # Region ids in the fabric map lit up at this step.
    active_regions: list[str]
    # Aggregate traffic crossing the fabric, terabits per second.
    fabric_tbps: int
    # Utilization of the busiest link, percent — the number that matters,
    # since a collective runs at the speed of its slowest path.
    peak_link_percent: int = Field(ge=0, le=100)
    # Packets discarded. Always zero: the fabric pauses or reroutes instead.
    dropped_packets: int = 0
    # Illustrative wall-clock seconds since power was applied.
    elapsed_seconds: int
    # UI dwell ticks; long stages (link training) get more.
    cycle_cost: int = 1

    # --- What losslessness costs. Zero drops is not free: the fabric buys it
    # with marks and pauses, and these two rows are the Ethernet counterpart
    # of the Quantum-X800 twin's sender-stall row. Illustrative.
    # The busiest drawn leaf-spine link, as "<leaf id>:<spine id>", set only
    # while it is saturated (>=90%) so the renderer can draw it hot.
    hot_link: str | None = None
    # Share of packets on the hot link carrying an ECN congestion mark.
    ecn_marked_percent: int = Field(default=0, ge=0, le=100)
    # PFC pause frames per second sent upstream from the hot port. Each one
    # stops a whole traffic class on the link behind it, innocent flows too.
    pfc_pauses_per_sec: int = 0

    # --- Failure-scenario fields. Every one defaults to "nothing is wrong",
    # so the happy-path trace is unchanged by their existence.
    # The leaf-spine link under suspicion, as "<leaf id>:<spine id>".
    sick_link: str | None = None
    # What the switch reports for that link. A gray failure is "up".
    sick_link_status: LinkStatus | None = None
    # True once per-link error telemetry has named the port. Until then the
    # renderer must draw the sick link exactly like a healthy one.
    sick_link_located: bool = False
    # True while routing is withdrawn from the sick link (no job traffic on it).
    traffic_steered: bool = False
    # Symbols the FEC corrected per second on the sick link's port, all eight
    # lanes (DCI-033): computed by ``twinkit.linkphy`` from the link's SNR
    # margin, never set by hand. A healthy 800 Gb/s port corrects millions a
    # second, so this is never zero on a live link; 0 means shut or retraining.
    symbol_errors_per_sec: int = 0
    # The sick link's SNR margin over the FEC's design threshold, dB (the
    # input every count on this row is computed from). None: no live link.
    link_margin_db: float | None = None
    # Codewords per second with more than 15 bad symbols: RS(544,514) cannot
    # repair them, and every frame riding on one fails its frame check.
    uncorrectable_codewords_per_sec: int = 0
    # The port's per-codeword correction histogram, codewords per second in
    # bins 0..15 corrected symbols and bin 16 uncorrectable (3 significant
    # figures). Its tail, not a nonzero counter, is where health shows.
    fec_histogram_per_sec: list[float] = Field(default_factory=list)
    # The DCI-033 three-state policy on that margin: healthy above +0.5 dB,
    # watch down to 0 dB, drain at or below it.
    link_state: Literal["healthy", "watch", "drain"] | None = None
    # Frames per second that arrived corrupt, were discarded by the frame
    # check, and had to be sent again by the sending NIC. This is NOT
    # ``dropped_packets``: that field counts congestion loss (a full buffer),
    # which stays zero. Corruption loss is a different mechanism with a
    # different cure, and the scenario exists to separate the two. Computed
    # since DCI-033 as the frame loss ratio times the frames the link carries;
    # under go-back-N each one also costs the frames sent behind it, which is
    # where the throughput goes.
    retransmits_per_sec: int = 0
    # All-reduce completion time in milliseconds — the number the training
    # team actually feels. 0 when no collective is being timed.
    collective_ms: int = 0

    # --- Pause-storm fields (TI-061); see _STORM_FIELDS above.
    # Drawn links held by pause, in the order they paused.
    paused_links: list[PausedLink] = Field(default_factory=list)
    # Endpoint racks with traffic NOT addressed to the hung NIC that pause has
    # stopped, sending or receiving.
    victim_endpoints: list[str] = Field(default_factory=list)
    # Packets the PFC watchdog discarded. They are also in dropped_packets.
    watchdog_dropped: int = 0
    # Drawn links reporting up, of 12. None outside the pause storm.
    links_up: int | None = None
    # The one port the watchdog has cut off, as "<leaf id>:<endpoint id>".
    isolated_port: str | None = None
    # Milliseconds since the NIC hung; elapsed_seconds is too coarse for it.
    since_hang_ms: float | None = None

    @model_serializer(mode="wrap")
    def _omit_idle_storm_fields(self, handler):
        data = handler(self)
        for name in _STORM_FIELDS:
            default = type(self).model_fields[name].get_default(call_default_factory=True)
            if getattr(self, name) == default:
                head, *rest = name.split("_")
                data.pop(name, None)
                data.pop(head + "".join(w.title() for w in rest), None)
        return data


class FabricResponse(CamelModel):
    trace: list[FabricState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # Which scenario this trace is; "healthy" is the original happy path.
    scenario: str = "healthy"


class Scenario(CamelModel):
    """One selectable trace. ``sources`` back the failure's behaviour."""

    id: str
    name: str
    summary: str
    # The counter the scenario is about, as a wire field name of FabricState.
    hero_field: str | None = None
    hero_label: str | None = None
    # Page prose that belongs to the scenario, leveled like everything else:
    # the paragraph over the map, the note under the telemetry panel, and the
    # playback hint (which names this scenario's longest stage).
    intro: str = ""
    telemetry_note: str = ""
    playback_hint: str = ""
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to AI networking;
    # spell out jargon (leaf/spine, incast, RoCE, ECN/PFC, adaptive routing,
    # CPO, SHARP, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "409.6 Tb/s switching capacity per system"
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


# --- Per-link loads (DCI-291) --------------------------------------------------
# Served on GET /api/linkloads, beside the trace and never in it: the healthy
# trace stays byte-identical, and FabricState.paused_links already means the
# pause storm's ordered list.

class DemandPart(CamelModel):
    spine: str
    percent: int


class DemandSplit(CamelModel):
    """The two uplinks into one leaf, read as one demand in percent of a link."""

    leaf: str
    parts: list[DemandPart]
    total_percent: int


class LinkLoadStep(CamelModel):
    step: int
    phase: str
    # Load on each drawn leaf-spine line, percent, keyed "<leaf id>:<spine id>"
    # like hot_link; the busier direction. Empty before traffic starts.
    link_load_percent: dict[str, int] = Field(default_factory=dict)
    # Drawn uplinks whose senders PFC is pausing on this step.
    pfc_paused_links: list[str] = Field(default_factory=list)
    demand: DemandSplit | None = None
    # Sum of the loads times the bundle size: closes on fabric_tbps.
    total_tbps: float = 0.0
    note: str = ""


class LinkLoadsResponse(CamelModel):
    # What one drawn line carries at 100 %: eight 800 Gb/s ports (an estimate).
    bundle_tbps: float
    bundle_note: str
    demand_leaf: str
    steps: list[LinkLoadStep]


# --- The reorder wait (DCI-293) -------------------------------------------------

class SprayCase(CamelModel):
    """One NIC choice on one step. Every NIC value is an option, not a claim."""

    policy: Literal["gbn", "sr"]
    timeout: Literal["none", "auto", "fixed", "custom"]
    window_max: int
    pause_us: float
    # The reorder wait in use, µs. 0 is the old trace's limit: a receiver
    # that is told of a loss at once.
    timeout_us: float
    # Share of the link's rate that survives the gray member's losses.
    goodput: float
    # Late frames mistaken for lost ones; None at timeout 0 (not modelled there).
    spurious_retx_per_sec: int | None = None
    # goodput with the spurious resends charged as well.
    goodput_all: float
    fabric_tbps: int
    collective_ms: int
    # Selective repeat: outstanding frames the wait needs, and its PSN bitmap.
    window_needed: int | None = None
    bitmap_bytes: int | None = None
    # One message of message_frames frames over the slow member: µs spent
    # sending frames again, and µs spent waiting for a recovery.
    bandwidth_us: float
    recovery_us: float
    dominant: Literal["bandwidth", "recovery", "neither"]


class GoodputPoint(CamelModel):
    timeout_us: float
    gbn: float
    sr244: float
    sr512: float
    sr1024: float


class SkewRow(CamelModel):
    """The timeout that keeps late frames under 1 in 1,000 (loose) and under
    1 in 100,000 (strict), for one pause length."""

    pause_us: float
    loose_us: float
    strict_us: float


class SprayStep(CamelModel):
    step: int
    phase: str
    # False where no flow is sprayed over two paths (no traffic, or the
    # second path has been withdrawn); every field below is then empty.
    sprayed: bool = False
    reason: str = ""
    slow_link: str | None = None
    fast_link: str | None = None
    slow_load_percent: int | None = None
    fast_load_percent: int | None = None
    pause_rate_hz: float = 0.0
    # Frame loss ratio on the slow member (from its margin; twinkit.linkphy).
    loss_ratio: float = 0.0
    # P(skew > t) = tail_prefactor exp(-t / tail_mean_us), pauses aside.
    tail_prefactor: float | None = None
    tail_mean_us: float | None = None
    skew: list[SkewRow] = Field(default_factory=list)
    # The same 1e-5 timeout under the heavy-traffic tail the spec proposed.
    heavy_strict_us: float | None = None
    best_timeout_gbn_us: float | None = None
    best_timeout_sr_us: float | None = None
    cases: list[SprayCase] = Field(default_factory=list)
    custom: SprayCase | None = None
    curve: list[GoodputPoint] = Field(default_factory=list)


class SprayResponse(CamelModel):
    scenario: str
    frame_ns: float
    rtt_us: float
    window_frames: int
    max_pause_us: float
    message_frames: int
    # One NIC setting for the whole fabric: the congestion step's 1e-5
    # timeout, per pause length.
    fixed_timeout_us: list[SkewRow]
    policies: list[str]
    timeouts: list[str]
    window_caps: list[int]
    pauses_us: list[float]
    intro: str
    estimate_note: str
    steps: list[SprayStep]
    sources: list[SourceLink] = Field(default_factory=list)


# --- The gray link, seen coming (DCI-033's prediction, GET /api/linkforecast) --


class ForecastDay(CamelModel):
    """One day of the drain forecast before the gray-link trace begins."""

    day: int
    margin_db: float
    slope_db_per_day: float
    days_to_drain: float | None
    days_to_gray: float | None
    state: Literal["healthy", "watch", "drain"]
    corrected_per_sec: float
    tail_bin: int
    uncorrectable_per_sec: int
    retransmits_per_sec: int


class LaneClassRow(CamelModel):
    """One lane class of twinkit.linkphy, on an 800 Gb/s port."""

    id: str
    label: str
    lanes: int
    line_rate_gbps: float
    symbol_rate_gbd: float
    threshold_ber: float
    snr_threshold_db: float
    corrected_per_sec: float
    cliff_top_db: float
    cliff_bottom_db: float
    gray_line_ber: float
    in_use: bool
    note: str


class LinkForecastResponse(CamelModel):
    lane: str
    lanes: int
    start_margin_db: float
    drift_db_per_day: float
    swing_db: float
    fit_days: int
    watch_db: float
    drain_db: float
    gray_db: float
    horizon_days: float
    intro: str
    note: str
    days: list[ForecastDay]
    lane_classes: list[LaneClassRow]
    sources: list[SourceLink] = Field(default_factory=list)
