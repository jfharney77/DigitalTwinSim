"""Data models for the network-fabrics simulator (physics_specs/03).

One flow-level fluid engine (no packets — per-link utilization from
routed flow demand) with three product personalities: the **E3200**
campus access line (PoE budgets, STP failover — the same physics at
human scale), the **SN6000** AI Ethernet fabric (ECMP hash collisions
vs adaptive routing, lossless RoCE, CPO vs pluggable optics power), and
the Dell-integrated **Quantum-X800** InfiniBand (lossless by
construction — drops are unexpressible — plus SHARP in-network
collectives).

Tick = one second. Conventions as everywhere in the suite.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import ConfigDict, Field, model_serializer

from twinkit.models import CamelModel, camel


class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration --------------------------------------------------------

Product = Literal["e3200", "sn6000", "x800"]
Pattern = Literal["uniform", "incast", "alltoall", "elephant"]

BufferPolicy = Literal["static", "dynamic"]
Placement = Literal["packed", "spread"]
# DCI-393: how a LAG picks its member, against the hash ECMP picked the spine
# with. See app/polarization.py.
LagHash = Literal["same", "affine-seed", "other-polynomial", "bit-slice"]


def _without(data: Any, absent: dict[str, Any]) -> Any:
    """Drop the named keys while they hold their absent value, under either
    the Python name or the wire name. Fields added by DCI-139 use it so an
    answer that does not use them is byte-identical to what it was before."""
    if isinstance(data, dict):
        for name, value in absent.items():
            for key in (name, _camel(name)):
                if key in data and data[key] == value:
                    del data[key]
    return data


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.title() for part in rest)


UPLINK_GBPS = {
    "e3200": [1, 10, 25],
    "sn6000": [400, 800],
    "x800": [400, 800],
}


class FabricConfig(CamelModel):
    product: Product = "sn6000"
    spines: int = Field(2, ge=1, le=8)
    leaves: int = Field(4, ge=2, le=16)
    endpoints_per_leaf: int = Field(16, ge=1, le=64)
    downlink_gbps: int = Field(400, ge=1, le=800)
    uplink_gbps: int = Field(800, ge=1, le=800)
    # SN6000 personality toggles.
    adaptive_routing: bool = False
    lossless_roce: bool = False
    cpo_optics: bool = False
    # X800.
    sharp: bool = False
    # How the transport recovers a frame the gray link lost (DCI-033):
    # go-back-N resends the window behind it, selective repeat only the frame.
    selective_retransmit: bool = False
    # DCQCN's CNP interval, the one congestion-control knob exposed (DCI-038):
    # a sender can cut its rate at most once per interval.
    cnp_interval_us: int = Field(50, ge=5, le=200)
    # How the lossless ports share the packet buffer (DCI-139). "static":
    # every port owns a fixed slice (what the twin always did). "dynamic":
    # a port may fill alpha times the buffer that is free right now.
    # ``buffer_alpha`` None reads the constant ``pfc_dt_alpha``. Both are
    # left off the wire at their defaults.
    buffer_policy: BufferPolicy = "static"
    buffer_alpha: float | None = Field(None, ge=0.25, le=8)
    # DCI-393: each leaf reaches each spine over a port-channel of this many
    # wires (1: a single link, what the twin always modelled). ``uplink_gbps``
    # is the port-channel's rate, so one wire carries uplink_gbps /
    # lag_members. ``lag_hash`` is how the leaf picks the wire and
    # ``spine_lag_hash`` how the spine picks one on the way down, both
    # against the hash ECMP chose the spine with. All three are left off the
    # wire at their defaults.
    lag_members: int = Field(1, ge=1, le=8)
    lag_hash: LagHash = "other-polynomial"
    spine_lag_hash: LagHash = "other-polynomial"
    # E3200 campus/PoE world (leaves = access switches).
    poe_aps: int = Field(0, ge=0, le=200)
    poe_cameras: int = Field(0, ge=0, le=200)
    poe_phones: int = Field(0, ge=0, le=200)
    poe_budget_w: int = Field(740, ge=0, le=2000)
    psu_redundant: bool = True

    @model_serializer(mode="wrap")
    def _defaults_off_the_wire(self, handler: Any) -> Any:
        return _without(handler(self), {
            "buffer_policy": "static", "buffer_alpha": None,
            "lag_members": 1, "lag_hash": "other-polynomial",
            "spine_lag_hash": "other-polynomial",
        })


class Workload(CamelModel):
    demand_gbps: int = Field(1000, ge=0, le=200000)
    pattern: Pattern = "uniform"
    collective_pct: int = Field(0, ge=0, le=100)  # all-reduce share (SHARP)
    # Incast pattern: senders converging on one receiver (DCI-038). The
    # default, 8, puts the receiver's port at the same load the old fixed
    # 4x concentration gave the presets' 8-leaf, 4-spine fabric.
    senders: int = Field(8, ge=2, le=64)
    # Flows each endpoint sends across the fabric (DCI-048). None: the
    # pattern's default (uniform and incast 8, elephant 1, all-to-all one per
    # remote endpoint). Hashing spreads many small flows evenly and a few
    # large ones badly, so this dial moves the worst link.
    flows_per_endpoint: int | None = Field(None, ge=1, le=1024)
    # TI-068: one all-to-all job of this many endpoints, and where the
    # scheduler put it. Read only for the all-to-all pattern on a leaf/spine
    # fabric; the demand is then the job's endpoints at line rate and
    # ``demand_gbps`` is ignored. ``placement`` None means packed. Both are
    # left off the wire while unset.
    job_endpoints: int | None = Field(None, ge=2, le=1024)
    placement: Placement | None = None

    @model_serializer(mode="wrap")
    def _unset_off_the_wire(self, handler: Any) -> Any:
        return _without(handler(self), {"job_endpoints": None, "placement": None})


EventAction = Literal[
    "set-workload",
    "kill-spine",
    "restore-spine",
    "kill-uplink",        # E3200: one of the access uplinks (STP failover)
    "gray-failure",       # a link's SNR margin falls to `value` dB (default: constant)
    "clear-gray",
    "drain-gray",         # take the gray link out of service (DCI-109)
    "undrain-gray",       # put it back
    "toggle-adaptive",
    "toggle-sharp",
    "kill-psu",           # E3200: PoE budget halves
]


class SimEvent(CamelModel):
    at_s: int = Field(ge=0)
    action: EventAction
    value: float | None = None
    workload: Workload | None = None


class Scenario(CamelModel):
    config: FabricConfig = FabricConfig()
    workload: Workload = Workload()
    duration_s: int = Field(600, ge=10, le=3600)
    events: list[SimEvent] = Field(default_factory=list)


RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

# --- Lossless Ethernet under overload (DCI-038, rocecc.py) -----------------

class EcnProfile(CamelModel):
    """RED/ECN marking at the egress queue."""

    kmin_kb: float = 5
    kmax_kb: float = 200
    pmax: float = 0.01


class DcqcnParams(CamelModel):
    cnp_interval_us: float = 50      # tau: at most one CNP per flow per interval
    alpha_timer_us: float = 55       # tau-prime
    g: float = 1 / 256
    rate_timer_us: float = 55        # T
    byte_counter_mb: float = 10      # B
    fast_recovery_stages: int = 5    # F
    rai_mbps: float = 40
    feedback_delay_us: float = 4     # tau-star: marked packet to rate cut


class PfcParams(CamelModel):
    shared_buffer_mb: float
    cable_m: float = 30
    mtu_bytes: int = 4158
    response_us: float = 1.0
    xon_fraction: float = 0.5        # X_on = xon_fraction * X_off
    signal_m_per_s: float = 2e8


class CongestionEpisode(CamelModel):
    """One synchronized burst on the hot link: N senders at line rate into
    one port of that rate, ECN marking, DCQCN cuts, PFC if a share of the
    queue passes XOFF. Sizes in kB (1,000 bytes), times in µs."""

    senders: int
    link_gbps: float
    peak_queue_kb: float
    peak_queue_fluid_kb: float
    ingress_ports: int
    per_port_kb: float
    xoff_kb: float
    xon_kb: float
    headroom_kb: float
    pfc_fired: bool
    pause_us: float
    ports_paused: int
    reaction_cuts: int               # ceil(log2 N)
    time_to_peak_us: float
    time_to_drain_us: float
    queue_delay_us: float            # peak queue over the link rate
    throttled_share: float           # share of demand DCQCN holds at the senders
    paused_capacity_gbps: float      # paused ports x pause time x port rate


class PfcReadout(CamelModel):
    """How many synchronized senders this switch absorbs before PFC fires,
    for the current hot link. None: no count up to ``max_senders`` pauses."""

    senders_until_pause: int | None
    max_senders: int
    xoff_kb: float
    headroom_kb: float
    shared_buffer_mb: float
    lossless_ports: int
    per_sender_kb: float             # tau x C: what each extra sender adds
    # DCI-139, present only under the dynamic threshold (sizes in MB).
    # ``xoff_mb`` is the per-port limit with ``hot_ports`` ingress ports
    # filling together, ``reserve_mb`` the buffer still free then,
    # ``victim_xoff_mb`` the threshold a quiet port's fresh burst meets
    # (alpha x reserve) and ``victim_fill_mb`` what it can queue before the
    # hot ports give anything back.
    alpha: float | None = None
    hot_ports: int | None = None
    xoff_mb: float | None = None
    reserve_mb: float | None = None
    victim_xoff_mb: float | None = None
    victim_fill_mb: float | None = None

    @model_serializer(mode="wrap")
    def _static_off_the_wire(self, handler: Any) -> Any:
        return _without(handler(self), dict.fromkeys(
            ("alpha", "hot_ports", "xoff_mb", "reserve_mb", "victim_xoff_mb",
             "victim_fill_mb")))


class BufferQuery(CamelModel):
    """The part of a build the buffer comparison depends on. Extra keys are
    refused so that no other request body is mistaken for one."""

    model_config = ConfigDict(extra="forbid")

    spines: int = Field(4, ge=1, le=8)
    endpoints_per_leaf: int = Field(16, ge=1, le=64)
    downlink_gbps: int = Field(400, ge=1, le=800)
    uplink_gbps: int = Field(800, ge=1, le=800)
    cnp_interval_us: int = Field(50, ge=5, le=200)


class BufferRow(CamelModel):
    """One sharing policy on one build. Sizes in MB."""

    policy: BufferPolicy
    alpha: float | None              # None for static slices
    xoff_mb: float                   # per-port XOFF with ``hot_ports`` hot
    one_port_mb: float               # one hot port's limit
    reserve_mb: float | None         # free with ``hot_ports`` hot; None: slices
    victim_fill_mb: float            # a quiet port's burst, before any give-back
    first_pause: int | None          # senders into one receiver; None: no pause
    crossover_ports: float | None    # static gives more above this many hot ports


class BufferReport(CamelModel):
    """Static slices against the dynamic threshold for one leaf (DCI-139),
    from the engine's own burst peak and constants."""

    shared_buffer_mb: float
    buffer_estimated: bool
    alpha_estimated: bool
    default_alpha: float
    lossless_ports: int
    headroom_kb: float
    pool_mb: float                   # B - P H
    hot_ports: int                   # ingress ports an incast arrives through
    link_gbps: float
    max_senders: int
    static: BufferRow
    dynamic: list[BufferRow]         # one row per slider position


class EcmpState(CamelModel):
    """Static-ECMP collisions on the live fabric (DCI-048): 2 x leaves groups
    of equal-cost links, ``flows_per_group`` flows hashed into each."""

    flows_per_group: int
    groups: int
    links_per_group: int
    fair_flows: float
    worst_link_flows: float
    imbalance_static: float
    imbalance: float              # what the worst link carries: adaptive or static
    adaptive: bool
    p_no_collision: float
    # DCI-393: present only when each spine is reached over a LAG
    # (``lag_members`` > 1). The links of a group are then single wires,
    # ``links_per_group`` = live spines x members, and the fair count is
    # taken over all of them, dark ones included.
    lag_members: int | None = None
    lag_hash: LagHash | None = None
    spine_lag_hash: LagHash | None = None
    polarization_gcd: int | None = None             # d on the uplinks, 1 if none
    downlink_polarization_gcd: int | None = None
    wires_used_fraction: float | None = None        # 1 / d: reachable, uplinks
    downlink_wires_used_fraction: float | None = None
    effective_links_per_group: int | None = None    # wires a leaf's flows can reach
    downlink_effective_links_per_group: int | None = None
    # A bound, not an identity: an XOR seed with an odd factor in gcd(S, m).
    approximate: bool | None = None
    # For each live spine, the members that can carry a flow up and down.
    lit_members: list[list[int]] | None = None
    downlink_lit_members: list[list[int]] | None = None

    @model_serializer(mode="wrap")
    def _no_lag_off_the_wire(self, handler: Any) -> Any:
        return _without(handler(self), {name: None for name in (
            "lag_members", "lag_hash", "spine_lag_hash", "polarization_gcd",
            "downlink_polarization_gcd", "wires_used_fraction",
            "downlink_wires_used_fraction", "effective_links_per_group",
            "downlink_effective_links_per_group", "approximate", "lit_members",
            "downlink_lit_members",
        )})


class LinkHealthState(CamelModel):
    """The sick link's physical layer, from its SNR margin (DCI-033). Rates
    are for the whole port: per-lane figures times the lane count."""

    margin_db: float
    pre_fec_ber: float
    mean_corrected_per_codeword: float
    corrected_symbols_per_s: float
    uncorrectable_codewords_per_s: float
    # Codewords per second by symbols corrected: bins 0..15, then uncorrectable.
    codeword_histogram_per_s: list[float]
    frame_loss_ratio: float
    goodput_go_back_n: float
    goodput_selective: float
    goodput_factor: float          # the one the configured transport gets
    retransmit: Literal["go-back-n", "selective"]
    window_frames: float
    lanes: int
    state: Literal["healthy", "watch", "drain"]


class DrainAdvice(CamelModel):
    """Keep the gray link or drain it (DCI-109), compared as completion-time
    factors under the engine's own queue rule. ``keep_cost`` is the one the
    workload's rule picks: the slowest flow for all-to-all and collective
    traffic, the mean flow otherwise. ``drain-later`` means the drain would
    pay at a quieter load but the survivors are past the queue knee now."""

    advice: Literal["keep", "drain", "drain-later"]
    rule: Literal["mean-flow", "slowest-flow"]
    drained: bool                      # a drain-gray event is in force
    spines: int                        # live uplinks on the leaf, the gray one included
    leaf_load_pct: float               # the leaf's worst uplink with no drain
    survivor_load_pct: float | None    # the same link once S - 1 carry the leaf
    survivors_overloaded: bool         # S rho / (S - 1) >= 1: they cannot carry it
    goodput_factor: float
    keep_cost_mean: float
    keep_cost_max: float
    keep_cost: float
    drain_cost: float | None           # None: no other live uplink
    # The margin at which draining starts to pay at this load, by bisection
    # (linkphy.drain_margin). None when no margin in the modelled range does.
    drain_margin_db: float | None


class JobState(CamelModel):
    """Where the all-to-all job sits and what that puts on the uplinks
    (TI-068). Offered load, before SHARP, imbalance or any throttling."""

    endpoints: int                  # the job's size, clamped to the fabric
    placement: Placement
    send_gbps: float                # each endpoint's send rate: its line rate
    leaf_endpoints: list[int]       # the job's endpoints on each leaf
    leaf_uplink_gbps: list[float]   # what each leaf sends up
    crossing_gbps: float            # the sum: traffic that crosses the spine
    remote_share_pct: float         # busiest leaf's endpoint: peers elsewhere
    busiest_uplink_pct: float       # that leaf's load over its live uplinks, balanced


class SimState(CamelModel):
    t: int
    # Flow accounting: delivered + lost == demanded (drop mode); in
    # lossless modes lost is zero by construction and the excess waits.
    demanded_gbps: float
    delivered_gbps: float
    lost_gbps: float
    dropped_pps: float
    pause_events_s: float      # lossless Ethernet: PFC pauses per second
    stall_us_per_s: float      # InfiniBand: credit-stall time
    worst_link_pct: float
    mean_link_pct: float
    oversub_ratio: float
    latency_us: float
    fct_ms: float              # flow-completion-time proxy (64 MB flow)
    allreduce_gbps: float      # effective collective rate (SHARP story)
    spines_alive: int
    # Power.
    fabric_power_w: float
    optics_power_w: float
    asic_power_w: float
    # The gray-failure liar: device status vs experienced goodput.
    status_all_green: bool
    goodput_penalty_pct: float
    # The same penalty as felt by the flows crossing the sick link.
    affected_flow_penalty_pct: float = 0.0
    # E3200 PoE.
    poe_budget_w: float
    poe_demand_w: float
    devices_powered: int
    devices_total: int
    region_load: dict[str, float]
    # V4: per-link utilization (%) — "l{leaf}-s{spine}" in the fabrics,
    # "a{access}-u{uplink}" in the campus tree. The drawn mesh's data.
    link_load: dict[str, float]
    # DCI-106: the link a gray failure made sick, while one is active (a
    # ``link_load`` key), and the engine's queue rule applied to every link's
    # drawn load. ``latency_us`` still uses the fabric-wide worst link.
    gray_link: str | None = None
    link_queue_mult: dict[str, float] = Field(default_factory=dict)
    # DCI-109: present while a gray link is carrying traffic or drained.
    drain_advice: DrainAdvice | None = None
    # DCI-048: the hash-collision model behind worst_link_pct. Flows per
    # ECMP group, the fair count per link, the expected count on the most
    # loaded link in the fabric, and the chance no group is uneven at all.
    # None on the campus tree, which has no ECMP group.
    ecmp: EcmpState | None = None
    # DCI-033: present while a gray-failure event is active.
    link_health: LinkHealthState | None = None
    # DCI-038: lossless Ethernet only. ``episode`` while the hot link is
    # past 100%; ``pfc`` on every tick.
    episode: CongestionEpisode | None = None
    pfc: PfcReadout | None = None
    # TI-068: present while an all-to-all job is placed; off the wire otherwise.
    job: JobState | None = None

    @model_serializer(mode="wrap")
    def _no_job_off_the_wire(self, handler: Any) -> Any:
        return _without(handler(self), {"job": None})


class CliffPoint(CamelModel):
    margin_db: float
    pre_fec_ber: float
    corrected_symbols_per_s: float     # one 100 Gb/s lane
    frame_loss_ratio: float
    goodput_go_back_n: float
    goodput_selective: float


class FlrCrossing(CamelModel):
    frame_loss_ratio: float
    margin_db: float


class DrainForecast(CamelModel):
    start_margin_db: float
    observed_days: int
    samples: int
    slope_db_per_day: float
    margin_now_db: float
    days_to_drain: float | None
    days_to_gray: float | None
    state: Literal["healthy", "watch", "drain"]
    step_detected: bool


class LinkHealthReport(CamelModel):
    """GET /api/linkhealth: the cliff, drawn from the same functions the
    engine calls, and one worked drain forecast."""

    default_margin_db: float
    margin_min_db: float
    margin_max_db: float
    watch_db: float
    drain_db: float
    snr_threshold_db: float
    ber_threshold: float
    reference_uplink_gbps: int
    window_frames: float
    cliff: list[CliffPoint]
    crossings: list[FlrCrossing]
    cliff_width_db: float
    forecast: DrainForecast
    assumptions: list[str]


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_worst_link_pct: float
    total_drops: float
    min_delivered_ratio: float
    seconds_congested: int
    peak_latency_us: float
    fabric_power_w: float


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Fabric maps ----------------------------------------------------------

RegionKind = Literal[
    "spine", "leaf", "endpoint", "optics", "telemetry", "manager",
    "access", "distribution", "device", "power",
]


class MapRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class FabricMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[MapRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ---------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    # V8: the canonical foil to run beside this preset (A/B compare).
    compare_preset_id: str | None = None
    config: FabricConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


class GuidedScenario(CamelModel):
    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str


# --- Lane health: the transmit laser's own readings (DCI-348) --------------

LaneCause = Literal["healthy", "wearing", "rapid", "past_headroom",
                    "path_loss", "receiver", "unexplained"]
LaneAction = Literal["none", "watch", "swap_next_window", "clean", "drain_now"]
BiasState = Literal["flat", "up", "curving", "pinned"]
TrendState = Literal["flat", "down", "up"]


class LaneReading(CamelModel):
    """One diagnostic sample of one lane, as a module reports it."""

    t_hours: float
    module_temp_c: float
    bias_ma: float
    tx_dbm: float
    rx_far_dbm: float | None        # the far end's receive power, same lane
    margin_far_db: float | None     # DCI-033's margin estimate at the far end


class LaneFit(CamelModel):
    t0_eff_k: float = camel("t0EffK")     # fitted thermal coefficient
    sigma_corr: float                     # scatter of the daily corrected bias, share of start
    a_rate: float                         # wear law, per (equivalent hour)^m
    m_exp: float
    m_fitted: bool                        # False: held at the estimate
    curvature_z: float                    # latest 28-day curvature statistic
    headroom_used: float                  # D / h
    p_ceiling_30d: float = camel("pCeiling30d")


class LaneVerdict(CamelModel):
    cause: LaneCause
    action: LaneAction
    evidence: list[str]                   # the numbers that decided it
    explanation: str                      # leveled
    days_to_fail: float | None            # to failure (rapid) or to the drain line
    p_fail_before_window: float | None    # before the next planned window
    p_fail_before_following: float | None  # before the window after it


class LaneTrends(CamelModel):
    bias: BiasState
    tx: TrendState
    rx: TrendState
    margin: TrendState
    bias_rise_pct: float                  # corrected bias over the record
    tx_change_db: float
    rx_change_db: float
    margin_change_db: float


class LaneHealth(CamelModel):
    id: str
    label: str
    port_temp_c: float
    age_days: float                       # at the last reading
    last: LaneReading
    trends: LaneTrends
    fit: LaneFit
    verdict: LaneVerdict
    bias_trace_pct: list[float]           # daily corrected bias over start, percent


class LaneRule(CamelModel):
    """One row of the localization table. ``*`` matches anything."""

    bias: str
    tx: str
    rx: str
    margin: str
    cause: LaneCause


class WearLawRow(CamelModel):
    exponent: float
    basis: str
    ceiling_multiple_for_1db: float = camel("ceilingMultipleFor1Db")
    margin_slope_db_per_day: float        # just after a ceiling reached at five years
    forecast_times_faster: float          # DCI-033's worked forecast against it


class AccelerationPoint(CamelModel):
    temp_c: float
    factor: float


class DetectorRow(CamelModel):
    window_days: int
    z: float
    k: int
    sigma_pct: float
    lanes: int
    caught: int
    missed: int
    warning_p10_days: float = camel("warningP10Days")
    warning_p50_days: float = camel("warningP50Days")
    warning_p90_days: float = camel("warningP90Days")
    false_alarms: int
    false_per_1000_lane_years: float = camel("falsePer1000LaneYears")
    is_default: bool


class FleetRow(CamelModel):
    age_years: float
    lanes: int
    past_ceiling: int
    reach_next_30d: int = camel("reachNext30d")
    hot_of_past: int
    sudden_next_30d: float = camel("suddenNext30d")


class SwapRule(CamelModel):
    job_gpus: int
    job_minutes_lost: float
    usd_per_gpu_hour: float
    job_cost_usd: float
    emergency_usd: float
    labour_usd: float
    module_usd: float
    life_share: float
    p_threshold: float
    window_days: float


class LaneHealthReport(CamelModel):
    """GET /api/lanehealth: seven synthetic lanes, one per cause, read the way
    an operator would read them; the table that decided each verdict; and the
    seeded simulations behind the catch rates. Every lane is an exhibit, not a
    link of the run on screen."""

    module_type: str
    record_days: int
    readings_per_day: int
    reference_temp_c: float
    headroom: float
    lanes: list[LaneHealth]
    rules: list[LaneRule]
    acceleration: list[AccelerationPoint]
    wear_laws: list[WearLawRow]
    detector: list[DetectorRow]
    fleet: list[FleetRow]
    swap: SwapRule
    sudden_failure_per_year: float
    sudden_note: str                      # leveled
    forecast_note: str                    # leveled
    detector_note: str                    # leveled
    assumptions: list[str]
    sources: list[str]
