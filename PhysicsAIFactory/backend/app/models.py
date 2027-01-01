"""Data models for the AI Factory capstone simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire; ``POST /api/simulate`` takes a ``Scenario`` and returns the
deterministic trace (the R760Thermal pattern). The subject here is not a
box but the whole factory: compute, fabric, data, facility, resilience,
and cost, rolled into one first-order model per subsystem so the coupling
between them — the thing the per-product sims each teach one piece of —
shows on a single dashboard.

The Scenario shape is deliberately the *interface* the eight physics apps
will eventually feed: each block of it (compute, fabric, data, facility,
resilience) is the summary a per-product engine could compute and hand
over. Until those apps exist, the aggregates here are honest estimates.
"""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer

from twinkit.models import CamelModel


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Factory configuration -------------------------------------------------

FabricType = Literal["spectrum-x", "quantum-ib"]
Cooling = Literal["liquid", "air"]
# How the facility sheds load at its budget (DCI-084). "clock" lowers GPU
# clock and voltage, the way accelerators are capped; "utilization" is the
# older linear model, kept so the two can be compared on one build.
CapMode = Literal["clock", "utilization"]

GPU_WATT_TIERS = [700, 1000, 1200]  # H100-class, B200-class, GB200-class


class ComputeBlock(CamelModel):
    """The training cluster: racks of XE9712-class 72-GPU systems."""

    racks: int = Field(8, ge=1, le=64)
    gpus_per_rack: int = Field(72, ge=8, le=72)
    # 0 W would leave the power cap nothing to scale (IMP-967).
    gpu_peak_w: int = Field(1200, ge=1)  # one of GPU_WATT_TIERS (validated as a rule)


class FabricBlock(CamelModel):
    """The scale-out network joining the racks."""

    type: FabricType = "quantum-ib"
    oversubscription: float = Field(1.0, ge=1.0, le=4.0)


class DataBlock(CamelModel):
    """The data platform, reduced to the number that gates training."""

    storage_gbps: float = Field(1200, ge=10, le=100000)  # aggregate GB/s


class FacilityBlock(CamelModel):
    """Power and cooling, reduced to a budget and a PUE class."""

    mw_budget: float = Field(1.5, ge=0.1, le=200)
    cooling: Cooling = "liquid"
    cap_mode: CapMode = "clock"


class ResilienceBlock(CamelModel):
    """Checkpoint discipline against the failure arithmetic of scale."""

    checkpoint_interval_min: int = Field(60, ge=5, le=1440)
    restart_min: int = Field(15, ge=1, le=240)
    gpu_mtbf_h: float = Field(50000, ge=1000, le=1000000)
    # TI-083. None: an unlimited, free spare pool (the model as it was).
    spare_gpus: int | None = Field(None, ge=0, le=576)
    spare_unit_gpus: int = Field(1, ge=1, le=72)   # GPUs one swap pulls
    repair_h: int = Field(24, ge=1, le=720)        # read only with a spare count

    @model_serializer(mode="wrap")
    def _omit_default_spares(self, handler: SerializerFunctionWrapHandler):
        # Left off the wire at the defaults so every answer that does not
        # count spares stays byte-identical.
        data = handler(self)
        for keys, default in ((("spareGpus", "spare_gpus"), None),
                              (("spareUnitGpus", "spare_unit_gpus"), 1),
                              (("repairH", "repair_h"), 24)):
            for k in keys:
                if k in data and data[k] == default:
                    del data[k]
        return data


class CostBlock(CamelModel):
    """Enough economics for a $/token proxy — deliberately coarse."""

    usd_per_kwh: float = Field(0.08, ge=0.01, le=1.0)
    capex_musd_per_rack: float = Field(3.0, ge=0.1, le=20.0)
    amortization_years: float = Field(4.0, ge=1.0, le=10.0)


class SiteEnv(CamelModel):
    """Where the factory sits, for the neutron flux (DCI-073)."""

    altitude_m: float = Field(0, ge=0, le=4500)
    geomag_factor: float = Field(1.0, ge=0.3, le=2.0)
    solar_factor: float = Field(1.0, ge=0.7, le=1.3)


SdcDetector = Literal["replica-hash", "loss-spike", "both", "replay"]


class VerifyPolicy(CamelModel):
    """Verify the training state every k-th checkpoint; keep R verified."""

    every_k_checkpoints: int = Field(32, ge=1, le=10000)
    cost_s: float = Field(30.0, ge=0, le=36000)
    detector: SdcDetector = "replica-hash"
    keep_verified: int = Field(3, ge=1, le=64)


class SoftErrorBlock(CamelModel):
    """Radiation soft errors (DCI-073), off by default so every existing
    trace is unchanged. Every per-structure number is illustrative."""

    enabled: bool = False
    site: SiteEnv = SiteEnv()
    verify: VerifyPolicy = VerifyPolicy()
    benign_fraction: float = Field(0.5, ge=0, le=1)       # corruption training absorbs
    post_reduction_share: float = Field(0.6, ge=0, le=1)  # SDC landing after the all-reduce
    large_magnitude_share: float = Field(0.1, ge=0, le=1)  # SDC in high exponent bits


_SOFT_DEFAULTS = (SoftErrorBlock().model_dump(by_alias=True), SoftErrorBlock().model_dump())


class FactoryConfig(CamelModel):
    compute: ComputeBlock = ComputeBlock()
    fabric: FabricBlock = FabricBlock()
    data: DataBlock = DataBlock()
    facility: FacilityBlock = FacilityBlock()
    resilience: ResilienceBlock = ResilienceBlock()
    costs: CostBlock = CostBlock()
    soft_errors: SoftErrorBlock = SoftErrorBlock()

    @model_serializer(mode="wrap")
    def _omit_default_soft_errors(self, handler: SerializerFunctionWrapHandler):
        # Left off the wire at its default so every answer that does not
        # use it stays byte-identical (DCI-073).
        data = handler(self)
        for k in ("softErrors", "soft_errors"):
            if k in data and data[k] in _SOFT_DEFAULTS:
                del data[k]
        return data


class TrainingJob(CamelModel):
    """The workload: what one GPU wants from the rest of the factory."""

    tokens_per_gpu_s: float = Field(200, ge=1, le=100000)
    data_gbps_per_gpu: float = Field(1.5, ge=0.01, le=100)
    state_gb_per_gpu: float = Field(10, ge=0.1, le=1000)
    ramp_h: int = Field(24, ge=1, le=336)
    # Share of a training step that waits on memory and does not stretch
    # when the clock slows. Same default as PhysicsCompute (estimate).
    mem_bound_fraction: float = Field(0.3, ge=0.0, le=0.9)


EventAction = Literal[
    "degrade-storage",   # value = % of nominal aggregate GB/s remaining
    "restore-storage",
    "warm-day",          # value = PUE penalty added (e.g. 0.2)
    "end-warm-day",
    "fail-gpus",         # value = extra GPUs lost at this hour
    "curtail",           # DCI-295: value = fraction of facility MW to shed (0..1)
    "end-curtail",
]

# How a curtailment is met (DCI-295). "clock": every GPU slows (DCI-084's
# cap). "shrink": an elastic job drops enough GPUs to idle. "stop": the job
# stops and every GPU idles.
CurtailMethod = Literal["clock", "shrink", "stop"]


class SimEvent(CamelModel):
    """A timed intervention, keeping the engine pure and runs reproducible."""

    at_h: int = Field(ge=0)
    action: EventAction
    value: float | None = None
    # DCI-295, read on "curtail" only: minutes of warning before ``at_h``,
    # and how the request is met.
    notice_min: int = Field(0, ge=0, le=1440)
    method: CurtailMethod = "clock"

    @model_serializer(mode="wrap")
    def _omit_curtail_defaults(self, handler: SerializerFunctionWrapHandler):
        # Left off the wire at the defaults so every scenario that does not
        # curtail stays byte-identical.
        data = handler(self)
        for keys, default in ((("noticeMin", "notice_min"), 0),
                              (("method",), "clock")):
            for k in keys:
                if k in data and data[k] == default:
                    del data[k]
        return data


class Scenario(CamelModel):
    config: FactoryConfig = FactoryConfig()
    job: TrainingJob = TrainingJob()
    duration_h: int = Field(720, ge=24, le=4320)
    events: list[SimEvent] = Field(default_factory=list)


# --- Validation rules -------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ------------------------------------------------------

Phase = Literal["procure", "install", "bringup", "train"]


class CurtailState(CamelModel):
    """DCI-295: one hour of a curtailment in force."""

    method: CurtailMethod
    target_mw: float               # what the utility's request allows
    delivered_mw: float            # facility draw this hour
    met: bool
    gpus_idled: int                # shrink and stop: GPUs parked at idle draw
    tokens_lost_b: float           # billions, since the request began


class CurtailSummary(CamelModel):
    """DCI-295: the run's curtailment, summed. With several requests the
    request fields describe the last one and the losses add."""

    method: CurtailMethod
    requested_fraction: float      # of facility MW
    notice_min: int
    baseline_mw: float             # facility draw the hour before
    target_mw: float
    peak_delivered_mw: float       # highest facility draw while in force
    met: bool                      # at or under the target every hour
    hours: int
    facility_cut_fraction: float   # delivered, against the baseline
    gpu_cut_fraction: float        # GPU power delivered, against the hour before
    baseline_tokens_per_s: float
    tokens_lost_b: float
    lost_factory_hours: float      # tokens lost / one baseline hour of tokens
    restarts: int
    rewind_b: float                # tokens rolled back to the last checkpoint
    checkpointed_on_notice: bool
    min_clock_fraction: float
    clock_floor_hit: bool
    max_gpus_idled: int


class SimState(CamelModel):
    """One sim hour; pure data the dashboard consumes."""

    t_h: int
    phase: Phase
    gpus_installed: int
    gpus_online: int
    # Headline instruments.
    tokens_per_s: float
    tokens_total_b: float          # billions, cumulative (rolls back on failure)
    gpu_idle_data_pct: float       # the hero number: idle because data was late
    usd_per_mtok: float            # $ per million tokens, cumulative proxy
    pue: float
    facility_mw: float
    # Utilization decomposition.
    gpu_util_pct: float
    data_util_pct: float
    fabric_eff_pct: float
    overhead_pct: float            # checkpoint + failure-restart tax
    # Data platform coupling.
    storage_demand_gbps: float
    storage_supply_gbps: float
    # Power identity: the four parts sum to it_mw; facility = it × PUE.
    gpu_mw: float
    fabric_mw: float
    storage_mw: float
    other_mw: float
    it_mw: float
    mw_budget: float
    power_capped: bool
    # GPU clock as a fraction of full: 1.0 unless the power cap is acting
    # through the clock this hour.
    clock_fraction: float = 1.0
    failures_cum: int
    cost_usd_m: float              # cumulative $M spent (energy + amortization)
    # Region id → 0–100 activity/health, for the factory diagram painting.
    region_status: dict[str, float]
    limiting_regions: list[str] = Field(default_factory=list)
    # TI-083, with a spare count only (absent otherwise).
    spares_free: int | None = None
    gpus_in_repair: int | None = None
    # DCI-295, while a curtailment is in force only (absent otherwise).
    curtailment: CurtailState | None = None

    @model_serializer(mode="wrap")
    def _omit_spares(self, handler: SerializerFunctionWrapHandler):
        return _omit_none(handler(self), ("sparesFree", "gpusInRepair",
                                          "spares_free", "gpus_in_repair",
                                          "curtailment"))


class LogEntry(CamelModel):
    t_h: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    time_to_first_token_h: int
    tokens_total_b: float
    avg_idle_data_pct: float
    avg_pue: float
    usd_per_mtok: float
    peak_facility_mw: float
    failures: int
    power_capped_hours: int
    # DCI-073, soft errors on only (absent otherwise).
    sdc_events: int | None = None
    sdc_detected: int | None = None
    sdc_escaped: int | None = None
    # TI-083, with a spare count only: training hours spent short of GPUs.
    spare_shortfall_h: int | None = None
    # DCI-295, with a curtail event only.
    curtailment: CurtailSummary | None = None

    @model_serializer(mode="wrap")
    def _omit_sdc(self, handler: SerializerFunctionWrapHandler):
        return _omit_none(handler(self), ("sdcEvents", "sdcDetected", "sdcEscaped",
                                          "sdc_events", "sdc_detected", "sdc_escaped",
                                          "spareShortfallH", "spare_shortfall_h",
                                          "curtailment"))


def _omit_none(data: dict, keys: tuple[str, ...]) -> dict:
    for k in keys:
        if k in data and data[k] is None:
            del data[k]
    return data


class SoftErrorReport(CamelModel):
    """What the 'Site and soft errors' panel shows (DCI-073). FIT is per
    1e9 GPU-hours. Illustrative per-structure inputs throughout."""

    altitude_m: float
    flux_n_cm2_h: float
    f_alt: float
    raw_fit_gpu: float
    due_fit_gpu: float
    sdc_fit_gpu: float
    cluster_due_every_h: float
    cluster_sdc_every_h: float       # after the benign fraction
    m_hw_h: float
    m_total_h: float
    interval_min: float              # Young/Daly refined, hardware crashes only
    interval_with_due_min: float
    q: float
    detector_blind: bool
    v_star_h: float | None
    k_star: int | None
    window_h: float                  # the policy's k x checkpoint period
    sdc_waste_pct: float | None      # at the policy's k
    sdc_waste_best_pct: float | None  # at k*
    keep_needed: int | None
    keep_ok: bool
    escape_prob: float
    note: str


class SpareRow(CamelModel):
    """One stocking level in the spares table (TI-083)."""

    units: int                       # spare swap units held
    gpus: int
    p_short: float                   # Poisson: share of time short of a spare
    run_shortfall_h: int             # this run's evenly spaced failures
    run_usd_per_mtok: float | None
    avg_usd_per_mtok: float | None   # Poisson average, job continues short
    wait_usd_per_mtok: float | None  # Poisson average, job stops while short


class SparesReport(CamelModel):
    mean_in_repair: float            # swap units in repair, on average
    unit_gpus: int
    repair_h: int
    chosen_gpus: int
    rows: list[SpareRow]
    best_units_continue: int | None
    best_units_wait: int | None
    about: str


class CurtailRow(CamelModel):
    """One way of meeting the same request (DCI-295)."""

    method: CurtailMethod
    played: bool                   # the method the trace on screen uses
    met: bool
    target_mw: float
    peak_delivered_mw: float
    facility_cut_fraction: float
    gpu_cut_fraction: float
    tokens_lost_b: float
    lost_factory_hours: float
    restarts: int
    rewind_b: float
    max_gpus_idled: int
    idled_fraction: float          # of the GPUs online
    min_clock_fraction: float
    clock_floor_hit: bool


class CurtailReport(CamelModel):
    """The three methods on one request, and the per-GPU closed forms."""

    requested_fraction: float
    notice_min: int
    hours: int
    baseline_mw: float
    rows: list[CurtailRow]
    cheapest: CurtailMethod | None      # fewest tokens lost among those that met it
    # Per GPU at full utilization, from the constants (estimates).
    clock_for_request: float | None     # clock that cuts GPU power by the fraction
    speed_for_request: float | None
    idled_for_request: float            # share of GPUs to idle for the same cut
    clock_floor_cut: float              # deepest GPU-power cut the clock carries
    clock_floor_speed: float
    about: str


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    soft_errors: SoftErrorReport | None = None
    spares: SparesReport | None = None
    curtailment: CurtailReport | None = None

    @model_serializer(mode="wrap")
    def _omit_soft(self, handler: SerializerFunctionWrapHandler):
        return _omit_none(handler(self), ("softErrors", "soft_errors", "spares",
                                          "curtailment"))


# --- Factory map (the block diagram) ----------------------------------------

RegionKind = Literal[
    "operations", "compute", "fabric", "data", "power", "cooling", "resilience",
]


class FactoryRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class FactoryMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[FactoryRegion]
    overview: str
    intro: str = ""
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ------------------------------------------------

class FactoryPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: FactoryConfig


class JobPreset(CamelModel):
    id: str
    name: str
    job: TrainingJob


class GuidedScenario(CamelModel):
    """A scripted walkthrough: sets the scenario, narrates what to watch,
    and ends with a question the user can verify by experiment."""

    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    """Explain-mode content: the equation behind a readout, with
    placeholders the frontend substitutes with live values."""

    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str


# --- The balancer (app/balance.py, DCI-009) -----------------------------------

BalanceObjective = Literal["tokens-per-dollar"]
BalanceKnob = Literal["storage", "fabric", "racks", "checkpoint"]
BalanceConstraint = Literal["data", "fabric", "power", "failures"]
BalanceStatus = Literal[
    "balanced",            # at least one step was taken and the result is feasible
    "already-balanced",    # no step was worth taking
    "no-feasible-build",   # even one rack does not fit the power budget
    "no-training-hours",   # the run ends before the first training hour
]
AlternativeVerdict = Literal[
    "taken", "better", "no-gain", "loses-tokens", "more-idle", "over-budget",
    "out-of-range",
]


class BalanceBudget(CamelModel):
    """What the balancer may not exceed, and what it is asked to reach."""

    # MW the facility may draw. None keeps the build's own facility budget.
    mw: float | None = Field(None, ge=0.1, le=200)
    # Cost target: $ per million tokens over the run. Reported as met or
    # not met; None means no target was set.
    usd_per_mtok: float | None = Field(None, gt=0, le=1e9)


class BalanceRequest(CamelModel):
    # Extra keys are refused so a Scenario (which carries events) is never
    # mistaken for a balance request: the balancer sizes for nominal
    # conditions and takes no timed events.
    model_config = ConfigDict(extra="forbid")

    config: FactoryConfig = FactoryConfig()
    job: TrainingJob = TrainingJob()
    duration_h: int = Field(720, ge=24, le=4320)
    objective: BalanceObjective = "tokens-per-dollar"
    budget: BalanceBudget = BalanceBudget()


class BalanceKnobs(CamelModel):
    """The four values the balancer searches."""

    racks: int
    storage_gbps: float
    oversubscription: float
    checkpoint_interval_min: int


class BuildMetrics(CamelModel):
    """One build's whole-run figures, measured from its trace."""

    tokens_b: float                 # billions of tokens kept, net of rollbacks
    cost_usd_m: float               # $M over the run: energy + amortization
    usd_per_mtok: float | None      # None when the run produced no tokens
    idle_data_pct: float            # mean over training hours
    fabric_loss_pct: float          # 100 - fabric efficiency
    overhead_pct: float             # mean checkpoint + restart share
    peak_facility_mw: float
    steady_facility_mw: float       # the sizing review's nominal draw
    mw_budget: float
    power_capped_hours: int
    feasible: bool                  # no validation error, never capped


class BalanceAlternative(CamelModel):
    """One single-knob neighbour of a build and what it would have done."""

    knob: BalanceKnob
    direction: Literal["up", "down"]
    # One increment, or (storage only, while short of data) a longer stride.
    size: Literal["one-increment", "quarter-gap", "half-gap", "whole-gap"] = "one-increment"
    knobs: BalanceKnobs | None      # None when the move leaves the model's range
    tokens_b: float | None = None
    usd_per_mtok: float | None = None
    idle_data_pct: float | None = None
    # % by which $/Mtok would fall (negative: it would rise).
    gain_pct: float | None = None
    verdict: AlternativeVerdict


class BalanceStep(CamelModel):
    index: int
    knob: BalanceKnob
    direction: Literal["up", "down"]
    constraint: BalanceConstraint   # the subsystem that was holding the build back
    forced: bool                    # taken to fit the budget, not for gain
    before: BalanceKnobs
    after: BalanceKnobs
    metrics_before: BuildMetrics
    metrics: BuildMetrics           # after the step
    gain_pct: float | None          # % fall in $/Mtok (trace-measured)
    alternatives: list[BalanceAlternative]
    narration: str = ""


class CheckpointReport(CamelModel):
    """The checkpoint interval for the final build, seeded and refined."""

    t_ckpt_s: float                 # one checkpoint write, seconds
    mtbf_cluster_h: float           # one failure somewhere every this many hours
    young_daly_min: float           # the seed: sqrt(2 * t_ckpt * MTBF_cluster)
    refined_min: float              # the minimiser of the waste function
    chosen_min: int                 # refined, as a whole minute inside 5..1440
    start_min: int
    bound: Literal["min", "max"] | None   # the model's range clipped the choice
    within_20_pct: bool             # chosen vs the Young/Daly seed
    waste_start_pct: float          # expected time lost at the start interval
    waste_chosen_pct: float         # and at the chosen one
    note: str = ""


class BalanceResult(CamelModel):
    status: BalanceStatus
    objective: BalanceObjective
    label: str = "best found"       # a greedy search does not prove a global optimum
    min_gain_pct: float             # a step must cut $/Mtok by at least this much
    start_knobs: BalanceKnobs
    start: BuildMetrics
    steps: list[BalanceStep]
    final_knobs: BalanceKnobs | None
    final: BuildMetrics | None
    final_config: FactoryConfig | None
    # The local check: every single-knob neighbour of the final build.
    neighbours: list[BalanceAlternative]
    locally_optimal: bool
    checkpoint: CheckpointReport | None
    cost_target_usd_per_mtok: float | None
    cost_target_met: bool | None
    evaluations: int                # distinct builds simulated
    headline: str = ""
    notes: list[str] = Field(default_factory=list)
