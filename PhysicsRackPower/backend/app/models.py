"""Data models for the rack PDU & UPS physics simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire. Scenario in (rack loads on three phase feeds + breaker ratings +
UPS battery + timed events), deterministic trace out — the
DellPowerEdgeR760Thermal pattern applied to the power layer under every
rack.

Scope framing (physics_specs/10-additional-products.md §6): correct
relationships and orders of magnitude, not an electrical-engineering
tool. Every constant lives in ``constants.py`` with a source field, and
readouts derived from estimates are badged in the UI.
"""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel, camel


class _Optional(CamelModel):
    """A model whose opt-in fields leave the wire when they hold their default.

    DCI-088, DCI-093 and DCI-113 add physics behind switches that default to
    today's behaviour. Their fields are listed in ``_OPTIONAL`` and are dropped
    from the serialised form while they equal the default, so every existing
    answer (golden digests, fixtures, the course's quotes) stays byte for byte
    what it was until a scenario turns one on."""

    _OPTIONAL: ClassVar[dict[str, Any]] = {}

    @model_serializer(mode="wrap")
    def _drop_defaults(self, handler: Any) -> Any:
        data = handler(self)
        if isinstance(data, dict):
            for name, default in self._OPTIONAL.items():
                if getattr(self, name) == default:
                    data.pop(name, None)
                    alias = type(self).model_fields[name].alias
                    if alias:
                        data.pop(alias, None)
        return data


class PlanBase(_Optional):
    """The planner's answer drops its two-PDU block (TI-046) when there is one
    PDU. Declared here so ``planner.py`` imports no typing machinery."""

    _OPTIONAL: ClassVar[dict[str, Any]] = {"failover": None}


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration ---------------------------------------------------------

Phase = Literal["A", "B", "C"]
Chemistry = Literal["vrla", "lithium"]

BREAKER_AMP_TIERS = [16, 20, 30, 32]
UPS_WH_TIERS = [500, 1000, 2000]

LOAD_SLOTS = 8  # fixed rack elevation: eight 1U/2U slots, 0 W = empty


# TI-046: the two PDUs of a redundant rack. Not the phases: "PDU A" and "PDU B"
# each carry all three of phases A, B and C.
Feed = Literal["A", "B"]


class PowerOnProfile(CamelModel):
    """DCI-300: what one of a server's power supplies does when its outlet is
    switched on. The inrush pair is the figure Dell's manuals print per power
    supply; the boot pair is the twin's estimate."""

    inrush_peak_a: float = Field(25, ge=0, le=200)   # per supply
    inrush_ms: float = Field(10, ge=0, le=1000)      # the stated window
    boot_multiplier: float = Field(1.3, ge=1, le=3)  # boot draw / steady draw
    boot_s: float = Field(90, ge=0, le=900)          # length of the boot plateau


class RackLoad(_Optional):
    """One server (or 0 W empty slot) plugged into a phase feed."""

    _OPTIONAL: ClassVar[dict[str, Any]] = {
        "cords": 2, "feed": "A", "power_on": None, "on_delay_s": 0.0,
    }

    label: str = "Server"
    power_w: float = Field(300, ge=0, le=2000)
    phase: Phase = "A"
    # TI-046, read only with RackConfig.second_feed. Two cords: one to each PDU
    # (on the same phase letter), the load split evenly. One cord: ``feed``.
    cords: Literal[1, 2] = 2
    feed: Feed = "A"
    # DCI-300. None: the load reappears at its steady watts, as it always did.
    power_on: PowerOnProfile | None = None
    # The outlet's own power-on delay, read with restart_plan "all-at-once".
    on_delay_s: float = Field(0.0, ge=0, le=600)


RestartPlan = Literal["all-at-once", "staggered"]
Harmonics = Literal["off", "pf-consistent", "class-d-limit"]
BatteryModel = Literal["linear", "kibam"]
BreakerModel = Literal["i2t", "thermal"]


BreakerCurve = Literal["B", "C", "D"]
TripLevel = Literal["sure", "may", "no"]
FEED_AMP_TIERS = [32, 40, 50, 63]


class FeedBreaker(CamelModel):
    """DCI-389: the breaker that feeds a PDU, above its three phase breakers.
    One device with linked poles: when it opens, all three phases of the PDU
    go dark (the twin's assumption for a three-phase PDU's supply)."""

    curve: BreakerCurve = "C"
    amps: int = 32                 # one of FEED_AMP_TIERS


class GeneratorConfig(CamelModel):
    """The standby generator the UPS bridges to (DCI-093). Off unless a
    scenario sets one. A failed attempt cranks ``crank_s`` then rests
    ``rest_s``; a first attempt that succeeds is ready after ``start_s``, a
    later one at the end of its crank. After ``attempts`` failures the
    controller locks out."""

    start_s: float = Field(10, ge=1, le=60)
    crank_s: float = Field(15, ge=1, le=60)
    rest_s: float = Field(15, ge=0, le=60)
    attempts: int = Field(3, ge=1, le=6)
    fails_first_attempts: int = Field(0, ge=0, le=6)
    ats_transfer_s: float = Field(2, ge=0, le=30)
    walk_in_s: float = Field(5, ge=0, le=60)


class RackConfig(_Optional):
    """The PDU + UPS hardware: three phase feeds behind per-phase
    breakers, all fed by one rack UPS."""

    _OPTIONAL: ClassVar[dict[str, Any]] = {
        "harmonics": "off", "battery_model": "linear", "generator": None,
        "breaker_model": "i2t", "breaker_preload_pct": None,
        "second_feed": False,
        "feed_breaker": None, "branch_curve": "C", "source_ohm": 0.35,
        "whip_length_m": 3.0, "whip_mm2": 2.5,
        "restart_plan": "all-at-once",
    }

    loads: list[RackLoad] = Field(
        default_factory=lambda: [RackLoad() for _ in range(LOAD_SLOTS)],
        min_length=LOAD_SLOTS, max_length=LOAD_SLOTS,
    )
    breaker_amps: int = 16          # one of BREAKER_AMP_TIERS, per phase
    ups_chemistry: Chemistry = "vrla"
    ups_nameplate_wh: int = 1000    # one of UPS_WH_TIERS
    ups_age_years: float = Field(0, ge=0, le=10)
    start_charge_pct: float = Field(100, ge=0, le=100)
    # DCI-088: the phases' harmonic spectrum. "off" is today's fundamental-only
    # twin; the other two are the standard's limit and the spread implied by
    # the twin's own power factor.
    harmonics: Harmonics = "off"
    # DCI-093: "linear" is today's Wh x efficiency / W; "kibam" is the two-well
    # battery with series resistance, solved at constant power.
    battery_model: BatteryModel = "linear"
    generator: GeneratorConfig | None = None
    # DCI-113: "i2t" is today's accumulator; "thermal" the two-body breaker.
    breaker_model: BreakerModel = "i2t"
    # Thermal breaker only: the steady load, % of rating, each breaker carried
    # before t = 0. None: steady at the t = 0 current.
    breaker_preload_pct: float | None = Field(None, ge=0, le=140)
    # TI-046: a second PDU (B) with its own breakers of the same rating. The
    # UPS backs PDU A only; PDU B is fed straight from the utility.
    second_feed: bool = False
    # DCI-389: the breaker above each PDU (None: not modelled, and a short
    # then opens only the phase breaker), the phase breakers' curve letter,
    # and the fault loop a ``short`` event is computed from. The three loop
    # defaults are estimates.
    feed_breaker: FeedBreaker | None = None
    branch_curve: BreakerCurve = "C"
    source_ohm: float = Field(0.35, ge=0.02, le=2.0)
    whip_length_m: float = Field(3.0, ge=0.5, le=50.0)
    whip_mm2: float = Field(2.5, ge=1.5, le=10.0)
    # DCI-300: how the outlets come back when power returns to a dark rack.
    # "all-at-once" uses each load's own on_delay_s (zero unless set);
    # "staggered" uses the planner's delays (restart.plan).
    restart_plan: RestartPlan = "all-at-once"


class Environment(CamelModel):
    room_temp_c: float = Field(25, ge=15, le=45)


EventAction = Literal[
    "utility-fail",     # mains drops; UPS carries the rack on battery
    "utility-restore",
    "move-load",        # index = load slot, phase = target feed
    "set-load",         # index = load slot, value = new watts
    "self-test",        # UPS measures true capacity; prediction corrected
    "fail-feed",        # TI-046: feed = the PDU that loses its supply
    "restore-feed",
    "short",            # DCI-389: index = the slot whose cord shorts
]


class SimEvent(_Optional):
    """A timed intervention — deterministic, so the engine stays pure and
    the trace reproducible."""

    _OPTIONAL: ClassVar[dict[str, Any]] = {"feed": None}

    at_s: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None
    phase: Phase | None = None
    feed: Feed | None = None


class Scenario(CamelModel):
    config: RackConfig = RackConfig()
    environment: Environment = Environment()
    duration_s: int = Field(600, ge=10, le=7200)
    events: list[SimEvent] = Field(default_factory=list)


# --- Validation rules -------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ------------------------------------------------------

class FeedState(CamelModel):
    """TI-046: one PDU's three breakers on one tick."""

    energised: bool             # False: failed, or nothing feeding it
    input_w: float
    phase_w: dict[str, float]
    phase_amps: dict[str, float]
    phase_pct: dict[str, float]     # of this PDU's breaker rating
    tripped_phases: list[Phase]
    neutral_amps: float
    # What each phase of this PDU would carry if the other PDU died now.
    failover_pct: dict[str, float]


class SimState(_Optional):
    """One sim tick; pure data the renderer consumes."""

    _OPTIONAL: ClassVar[dict[str, Any]] = {
        name: None for name in (
            "neutral_rms_amps", "neutral_fundamental_amps", "neutral_triplen_amps",
            "thd_pct", "displacement_pf", "true_pf", "k_factor", "neutral_vs_phase",
            "cell_voltage", "battery_current_a", "available_charge_pct",
            "bound_charge_pct", "max_power_w", "end_reason", "generator_state",
            "breaker_theta", "trip_eta_s", "mean_amps_60s", "rms_amps_60s",
            "feeds",
            "fault_amps", "fault_slot", "branch_trip", "feed_trip",
            "selective", "feed_open",
        )
    }

    t: int
    utility_on: bool
    on_battery: bool
    rack_powered: bool
    # Per-phase electrical state. Conservation identity, asserted every
    # tick in the tests: sum of live outlet watts == sum of phase watts
    # == PDU input watts.
    phase_a_w: float
    phase_b_w: float
    phase_c_w: float
    phase_a_amps: float
    phase_b_amps: float
    phase_c_amps: float
    phase_a_pct: float          # of breaker rating
    phase_b_pct: float
    phase_c_pct: float
    tripped_phases: list[Phase]
    imbalance_pct: float        # max deviation from the phase average
    # Fundamental current in the shared neutral: the length of the phasor
    # sum of the three phase currents (engine.neutral_current). Zero when
    # the phases carry equal amps. No breaker watches it in this twin.
    neutral_amps: float
    pdu_input_w: float
    # UPS state.
    ac_input_w: float           # drawn from the utility (0 on battery)
    battery_output_w: float     # drawn from the battery (0 on utility)
    inverter_loss_w: float
    charge_draw_w: float
    charge_pct: float           # of the battery's TRUE (faded) capacity
    battery_wh_remaining: float
    predicted_runtime_min: float  # what the front panel believes
    actual_runtime_min: float     # what the faded battery can really do
    self_tested: bool
    # Region id → live watts, for the rack elevation coloring. Keys must
    # exist in the anatomy (asserted in tests).
    region_watts: dict[str, float]
    # --- DCI-088, harmonics on only ------------------------------------------
    neutral_rms_amps: float | None = None        # every order, true RMS
    neutral_fundamental_amps: float | None = None  # from I_1, not phase RMS
    neutral_triplen_amps: float | None = None    # orders 3, 9, 15, ... together
    thd_pct: float | None = None                 # current THD of the supplies
    displacement_pf: float | None = None         # cos phi_1
    true_pf: float | None = None                 # cos phi_1 / sqrt(1 + THD^2)
    k_factor: float | None = None
    neutral_vs_phase: float | None = None        # neutral RMS / largest phase RMS
    # --- DCI-093, battery_model "kibam" only ---------------------------------
    cell_voltage: float | None = None            # terminal V per cell
    battery_current_a: float | None = None
    available_charge_pct: float | None = None    # y1 as % of the faded charge
    bound_charge_pct: float | None = None        # y2 as % of the faded charge
    max_power_w: float | None = None             # E^2/(4R) x cells x eta, now
    end_reason: str | None = None                # "empty", "cutoff", "collapse"
    generator_state: str | None = None
    # --- DCI-113, breaker_model "thermal" only -------------------------------
    breaker_theta: dict[str, float] | None = None   # theta / k^2, 1 = trip
    trip_eta_s: dict[str, float | None] | None = None  # None: never at this current
    mean_amps_60s: dict[str, float] | None = camel("meanAmps60s", default=None)
    rms_amps_60s: dict[str, float] | None = camel("rmsAmps60s", default=None)
    # --- TI-046, second_feed only --------------------------------------------
    # With two PDUs the top-level phase watts and amps are both PDUs' together,
    # the phase percent is the higher of the two breakers', and the neutral,
    # harmonic and thermal-breaker readouts are the worse PDU's.
    feeds: dict[str, FeedState] | None = None
    # --- DCI-389, from a ``short`` event on -----------------------------------
    # The prospective fault current of the latest short, the slot it was on,
    # each breaker's instantaneous answer to it, and whether only the phase
    # breaker opened. ``feed_trip`` and ``selective`` need a feed breaker.
    fault_amps: float | None = None
    fault_slot: int | None = None
    branch_trip: TripLevel | None = None
    feed_trip: TripLevel | None = None
    selective: bool | None = None
    # PDUs whose feed breaker is open (feed_breaker configured only).
    feed_open: list[Feed] | None = None


class CoordinationDevice(CamelModel):
    """One breaker's instantaneous band in amps: it may trip from ``may_amps``
    and is sure to at ``sure_amps``."""

    name: str
    curve: BreakerCurve
    rating_amps: float
    may_amps: float
    sure_amps: float


class Coordination(CamelModel):
    """DCI-389: the two breakers' bands and the fault they were asked about.
    Present when a feed breaker is configured or a short happened."""

    branch: CoordinationDevice
    feed: CoordinationDevice | None = None
    limit_amps: float | None = None       # selective below this
    limit_loop_ohm: float | None = None   # the loop impedance that gives it
    source_ohm: float
    cable_ohm: float
    prospective_fault_amps: float         # at this source and cable
    shorted: bool
    fault_amps: float | None = None       # the short that happened
    branch_trip: TripLevel | None = None
    feed_trip: TripLevel | None = None
    selective: bool | None = None
    feed_opened: bool = False
    worst_case_played: bool = False
    reason: str = ""


class RestartOutlet(CamelModel):
    """One outlet's place in the restart."""

    slot: int
    label: str
    phase: Phase
    role: str                  # network, storage or compute, from the label
    delay_s: float
    inrush_peak_a: float


class RestartBreaker(CamelModel):
    """One phase breaker at the restore: how many supplies it feeds, how many
    may start together, and the largest group it was asked to start."""

    feed: Feed
    phase: Phase
    supplies: int
    per_window: int            # k = floor(I_mag / (margin x I_pk))
    worst_group: int           # most supplies switched on in one instant
    worst_peak_a: float        # their inrush ceilings, added
    restore_s: float           # last group's delay on this breaker
    tripped: bool              # opened on inrush at the restore


class Restart(CamelModel):
    """DCI-300: the restart as planned and, if power came back to a dark rack,
    as it went. Present when any load has a power-on profile."""

    plan: RestartPlan
    magnetic_amps: float       # the instant trip the engine checks against
    margin: float              # the planner's margin on it (estimate)
    gap_s: float
    boot_trip_multiple: float | None = None   # I2t: load x rating a plateau must reach
    outlets: list[RestartOutlet]
    breakers: list[RestartBreaker]
    restore_s: float           # whole rack switched on after this many seconds
    restored_at_s: int | None = None          # when power returned, if it did
    tripped_on_restore: list[Phase] = Field(default_factory=list)


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(_Optional):
    _OPTIONAL: ClassVar[dict[str, Any]] = {
        name: None for name in (
            "runtime_linear_min", "runtime_kibam_min", "ride_through_margin_s",
            "worst_breaker_theta", "first_trip_s", "mean_over_continuous",
            "rms_over_continuous", "worst_failover_pct", "coordination",
            "restart",
        )
    }

    peak_input_w: float
    worst_imbalance_pct: float
    battery_capacity_fraction: float   # the fade the sim applied
    predicted_runtime_min_at_failure: float
    actual_runtime_min_survived: float
    tripped_phases: list[Phase]
    rack_went_dark: bool
    dark_reason: str = ""
    # DCI-093 (kibam): both models' runtime at the first transfer, and the
    # battery's runtime minus the generator's demand (None without one).
    runtime_linear_min: float | None = None
    runtime_kibam_min: float | None = None
    ride_through_margin_s: float | None = None
    # DCI-113 (thermal): hottest breaker (theta / k^2), first thermal trip, and
    # the phases over the continuous-load line by 60 s mean and by 60 s RMS.
    worst_breaker_theta: float | None = None
    first_trip_s: int | None = None
    mean_over_continuous: list[Phase] | None = None
    rms_over_continuous: list[Phase] | None = None
    # TI-046 (second_feed): the highest failover percent on any tick.
    worst_failover_pct: float | None = None
    # DCI-389 (a feed breaker or a short).
    coordination: Coordination | None = None
    # DCI-300 (a load with a power-on profile).
    restart: Restart | None = None


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Rack map ---------------------------------------------------------------

RegionKind = Literal["load", "pdu", "ups", "battery"]


class RackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class RackMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[RackRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ------------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: RackConfig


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
