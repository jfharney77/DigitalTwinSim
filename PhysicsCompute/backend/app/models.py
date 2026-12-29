"""Data models for the AI-compute physics simulator (physics_specs/01).

One app, three system personalities on a shared engine:

* **XE7745** — 4U air-cooled PCIe-GPU server: positional thermal
  inequality across eight riser slots, a fan wall whose overhead is
  non-trivial at full bore.
* **XE9680** — 6U 8-way HGX server: one SXM baseboard with shared
  thermal fate, per-GPU NICs, and the data-starvation slider that links
  this app to the storage suite.
* **XE9712 + IR7000** — the rack as the unit: liquid loop to a CDU,
  busbar power shelves, residual air fraction, and the IR7000's
  budget-validation rules (built as one model, per the spec's
  implementation note).

Plus the iDRAC panel: a mock Redfish thermal endpoint shaped from the
live SimState (``redfish.py``) — the "from sim to twin" closer.

Conventions as everywhere: snake_case in Python, camelCase on the wire;
``POST /api/simulate`` takes a Scenario, returns the deterministic
trace; the frontend owns the playback clock. Constants live in
``constants.py`` with sources; estimates are flagged.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel


class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration --------------------------------------------------------

Product = Literal["xe7745", "xe9680", "xe9712"]

CPU_TDP_TIERS = [250, 300, 350, 400, 500]
PCIE_GPU_TDP = [300, 450, 600]           # XE7745: double-wide cards up to 600 W (Dell spec sheet)
SXM_GPU_TDP = [700, 1000]                # XE9680: H100-class / B200-class
PSU_7745_W = [2900, 3200]                # one 3200 W Titanium PSU: 2900 W on 200–220 V input
SHELF_KW = [66, 132, 198]                # 2, 4 or 6 of Dell's 33 kW power shelves


# DCI-098: which fan law the engine runs (twinkit/fancontrol.py).
FanController = Literal["integral", "pi", "pi-fixed"]


# DCI-275: the supply's efficiency at full load. "earlier" is the 94 % every
# earlier trace used, which has no source; "certified" is the 91 % minimum of
# an 80 PLUS Titanium supply (230 V internal redundant). The other points are
# the same.
PsuCurve = Literal["earlier", "certified"]


class SystemConfig(CamelModel):
    """A wattage, a capacity or a flow below zero describes no machine, and a
    negative GPU TDP drove the silicon below absolute zero in the fatigue
    model (OverflowError, a 500 from POST /api/simulate; pinned in
    tests/test_properties.py). The tiers above are what the
    presets ship; the floor is the only bound the physics gives."""

    product: Product = "xe9680"
    cpu_tdp_w: int = Field(350, ge=0)    # per socket, 2 sockets (air products)
    # XE7745 only:
    pcie_gpus: int = Field(8, ge=0, le=8)
    pcie_gpu_tdp_w: int = Field(450, ge=0)
    psu_capacity_w: int = Field(2800, ge=0)  # per PSU, N+N (XE7745/XE9680)
    # XE9680 only:
    sxm_gpu_tdp_w: int = Field(1000, ge=0)  # ×8, fixed count
    nics: int = Field(8, ge=0, le=10)    # one 400G NIC per GPU
    # XE9712 / IR7000 rack:
    trays: int = Field(18, ge=1, le=18)  # 4 GPUs + 2 CPUs per tray
    shelf_capacity_kw: int = Field(132, ge=0)  # power-shelf budget (IR7000 rule)
    manifold_capacity_lpm: int = Field(200, ge=0)  # coolant the manifolds can carry
    coolant_supply_c: float = Field(25, ge=17, le=45)
    coolant_flow_lpm: int = Field(120, ge=30, le=240)
    # Fan loop (DCI-098). "integral" is the law every earlier trace used
    # (rpm += kp × error, an integral controller); "pi" is a PI whose gain
    # is scheduled on the engine's own plant; "pi-fixed" one fixed gain.
    # Left out of serialization while default, so earlier bodies and
    # digests are byte-identical.
    fan_controller: FanController = "integral"
    # The supply's full-load point (DCI-275); left out of serialization on
    # "earlier", so every earlier body and digest is byte-identical.
    psu_curve: PsuCurve = "earlier"

    @model_serializer(mode="wrap")
    def _omit_default_fan_controller(self, handler):
        data = handler(self)
        if self.fan_controller == "integral":
            data.pop("fan_controller", None)
            data.pop("fanController", None)
        if self.psu_curve == "earlier":
            data.pop("psu_curve", None)
            data.pop("psuCurve", None)
        return data


Parallelism = Literal["independent", "sync_training"]
SolderSet = Literal["sac305", "snpb"]


class Workload(CamelModel):
    """Demand dials. ``data_feed_pct`` is the data-starvation slider
    (spec 01, XE9680): the storage pipeline's delivery rate as a cap on
    effective GPU utilization — 100 means fully fed."""

    gpu_pct: int = Field(0, ge=0, le=100)
    cpu_pct: int = Field(0, ge=0, le=100)
    data_feed_pct: int = Field(100, ge=0, le=100)
    # The pace model (MODEL.md). ``independent`` is the original ledger:
    # replicas that never wait for each other, throughput following the mean
    # power clamp. ``sync_training`` puts a barrier at the end of every step,
    # so the slowest GPU sets the pace and the others wait for it.
    parallelism: Parallelism = "independent"
    # Run-to-run spread of one GPU's step time, as a standard deviation in
    # percent of its mean. Sync training only.
    jitter_pct: float = Field(0, ge=0, le=15)
    # Share of an unclamped step that does not speed up with the clock.
    mem_bound_fraction: float = Field(0.3, ge=0, le=0.9)
    # Cap every GPU to the slowest one's clock. Sync training only.
    pace_steering: bool = False


class Environment(CamelModel):
    inlet_c: float = Field(22, ge=15, le=45)


EventAction = Literal[
    "set-workload",
    "set-inlet",
    "set-data-feed",       # value: %
    "set-coolant-supply",  # value: °C (CDU excursion)
    "degrade-pump",        # value: fraction of flow lost, 0–1
    "restrict-tray",       # index: tray whose coolant is restricted
    "kill-psu",
]


class SimEvent(CamelModel):
    at_s: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None
    workload: Workload | None = None


class Scenario(CamelModel):
    config: SystemConfig = SystemConfig()
    workload: Workload = Workload()
    environment: Environment = Environment()
    duration_s: int = Field(900, ge=10, le=7200)
    events: list[SimEvent] = Field(default_factory=list)
    # Which published Norris-Landzberg parameter set the solder-wear ledger
    # uses (MODEL.md section 2). Post-processing only: it never moves the trace.
    solder: SolderSet = "sac305"


RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

class SimState(CamelModel):
    t: int
    powered_on: bool
    # Power balance: components sum to dc_power_w (asserted every tick).
    cpu_power_w: float
    gpu_power_w: float
    nic_power_w: float
    base_power_w: float
    fan_power_w: float
    pump_power_w: float
    dc_power_w: float
    ac_power_w: float
    psu_efficiency: float
    alive_psus: int
    # Thermals.
    gpu_temp_hot_c: float      # worst airflow/coolant position
    gpu_temp_cool_c: float     # best position
    cpu_temp_c: float
    gpus_throttled: int
    # Liquid loop (XE9712 only; zeros elsewhere). Heat split identity:
    # liquid_watts + air_watts == dc_power_w, exactly.
    liquid_watts: float
    air_watts: float
    coolant_supply_c: float
    coolant_return_c: float
    coolant_delta_t_c: float
    flow_lpm: float
    # Airflow (air products).
    fan_rpm_pct: float
    # Performance & the starvation ledger.
    effective_gpu_util_pct: float
    tokens_per_s: float
    gpu_hours_wasted: float    # cumulative, stalls × GPUs
    cooling_overhead_pct: float  # (fan + pump) / IT power
    region_temps: dict[str, float]
    # Pace model (MODEL.md), reported in both parallelism modes from this
    # tick's clamps. Paces are fractions of an unclamped, jitter-free step
    # rate; zero when the system is off or carries no GPU.
    pace_sync: float = 0.0           # 1 / E[slowest GPU's step time]
    pace_independent: float = 0.0    # mean of each GPU's own rate
    pace_setter_position: int | None = None  # slowest position; None when all agree
    clock_by_position: list[float] = Field(default_factory=list)
    pace_by_position: list[float] = Field(default_factory=list)  # each position alone
    barrier_wait_w: float = 0.0      # GPU watts spent waiting at the barrier
    joules_per_token: float = 0.0    # DC watts over tokens/s; 0 when no tokens
    # Per position (DCI-096). seat_inlet_c is what cools the position this
    # tick: room inlet plus the model's preheat on the air servers, the local
    # coolant temperature on the rack. seat_headroom_c is gpu_throttle_c minus
    # the position's die temperature; it goes negative above the line.
    seat_inlet_c: list[float] = Field(default_factory=list)
    seat_headroom_c: list[float] = Field(default_factory=list)
    # Solder-wear ledger (MODEL.md section 2) for the hottest GPU, counted on
    # the trace up to this tick, in reference cycles. Closed cycles never
    # come back; the open residue can merge into a full cycle later.
    fatigue_closed_ref: float = 0.0
    fatigue_open_ref: float = 0.0


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_dc_w: float
    steady_dc_w: float
    idle_dc_w: float
    peak_tokens_per_s: float
    gpu_hours_wasted: float
    throttle_seconds: int
    shutdown: bool
    shutdown_reason: str = ""
    # Pace model (MODEL.md). Losses are over the powered-on ticks of the run.
    straggler_loss_pct: float = 0.0      # 1 - sum(pace_sync) / sum(pace_independent)
    limit_cycle_loss_pct: float = 0.0    # 1 - mean_t(min_i pace) / min_i(mean_t pace)
    tokens_total: float = 0.0
    joules_per_token: float = 0.0        # DC energy over tokens, whole run
    barrier_wait_wh: float = 0.0
    # The steering optimizer's answer for the workload and inlet the run
    # ends on (air-cooled products with GPUs under load; None otherwise).
    best_fan_pct: float | None = None
    best_tokens_per_joule: float | None = None
    best_pace: float | None = None
    best_clamp: float | None = None
    throughput_free_fan_pct: float | None = None
    throughput_free_tokens_per_joule: float | None = None
    # Solder wear of the hottest GPU (MODEL.md section 2), in reference
    # cycles per day. Comparative, never a lifetime.
    wear_ref_cycles_per_day: float = 0.0


class FatigueCycle(CamelModel):
    range_k: float
    mean_c: float
    peak_c: float
    weight: float          # 1.0 full, 0.5 half
    damage_ref: float      # this cycle's contribution in reference cycles


class FatigueLedger(CamelModel):
    """Solder-joint wear for one GPU temperature series (MODEL.md section 2).
    Comparative: in reference cycles, never a lifetime."""
    position: Literal["hot", "cool"]
    counted_from_s: float        # end of the cold-start warm-up; earlier is not counted
    cycles: list[FatigueCycle]   # the largest by damage, at most 200
    cycles_omitted: int          # counted but left out of ``cycles``
    omitted_damage_ref: float
    full_cycles: float           # full cycles plus half the half cycles
    cycles_per_day: float        # the one frequency used for every cycle
    max_range_k: float
    damage_ref: float
    wear_ref_cycles_per_day: float
    parameter_set: SolderSet


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    fatigue: list[FatigueLedger] = Field(default_factory=list)


# --- System maps ----------------------------------------------------------

RegionKind = Literal[
    "gpu", "cpu", "memory", "storage", "network", "nvswitch", "cooling",
    "power", "management", "cdu", "manifold", "tray",
]


class SystemRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class SystemMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[SystemRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ---------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    # V8: the canonical foil to run beside this preset (A/B compare).
    compare_preset_id: str | None = None
    config: SystemConfig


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
    # Config preset the A/B panel opens against, when the question needs one.
    compare_preset_id: str | None = None


class Intro(CamelModel):
    """The simulator page's opening paragraph, leveled like the rest."""
    title: str
    text: str


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str
