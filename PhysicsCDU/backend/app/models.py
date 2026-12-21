"""Data models for the PowerCool CDU C7000 / PowerRack / IRC physics twin.

Same conventions as every twin in this repo: snake_case in Python,
camelCase over the wire. Same pattern as the R760 thermal simulator:
``POST /api/simulate`` takes a ``Scenario`` (CDU configuration, rack
payload, environment, timed events) and returns the deterministic
timestepped trace the pure engine computes. The frontend owns only the
playback clock.

Scope framing: a simplified, legible model of a coolant distribution
unit — primary (facility water) loop, plate heat exchanger, secondary
(rack coolant) loop — with the Integrated Rack Controller as the policy
layer above it. Correct relationships and orders of magnitude, not CFD
and not a pump datasheet. Every constant lives in ``constants.py`` with
a source field; estimates are flagged through to the UI.
"""

from __future__ import annotations

from typing import Annotated, Literal

from annotated_types import Ge, Le
from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz


def _drop_none(d, keys):  # type: ignore[no-untyped-def]
    """Leave opt-in fields out of a dump while they are unset, so every
    answer that does not use them stays byte-identical to the answers
    from before they existed (golden digests, ``#run=`` links)."""
    if isinstance(d, dict):
        for k in keys:
            if k in d and d[k] is None:
                del d[k]
    return d


_SCENARIO_OPTIONAL = ("manifold", "economizer", "strainer", "loop_pressure",
                      "loopPressure")
_SIMSTATE_OPTIONAL = (
    "bank_flow_lpm", "bankFlowLpm", "bank_outlet_c", "bankOutletC",
    "bank_chip_c", "bankChipC", "manifold_dp_kpa", "manifoldDpKpa",
    "manifold_hydraulic_w", "manifoldHydraulicW", "manifold_epsilon",
    "manifoldEpsilon", "worst_bank", "worstBank", "hottest_bank",
    "hottestBank", "flow_spread_pct", "flowSpreadPct", "strainer_dp_kpa",
    "strainerDpKpa", "hx_dp_kpa", "hxDpKpa", "pump_head_kpa", "pumpHeadKpa",
    "tank_kpa_g", "tankKpaG", "suction_kpa_abs", "suctionKpaAbs",
    "vapour_kpa", "vapourKpa", "npsha_m", "npshaM", "npshr_m", "npshrM",
    "npshr_quadratic_m", "npshrQuadraticM", "npsh_ratio", "npshRatio",
    "cavitating", "npsh_limited_lpm", "npshLimitedLpm",
    "high_point_kpa_abs", "highPointKpaAbs", "high_point_below_room",
    "highPointBelowRoom", "room_kpa_abs", "roomKpaAbs",
)
_SUMMARY_OPTIONAL = ("economizer",)


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration ---------------------------------------------------------

IrcPolicy = Literal["coordinated", "uncoordinated"]
# What the coordinated controller does once the chillers have stopped
# (DCI-108): go on holding the silicon target, or set one cap at the moment
# of the outage, sized to last until the plant's expected restart.
OutagePolicy = Literal["hold-target", "flat-cap"]
TankKind = Literal["mixed", "stratified"]
UpsLoad = Literal["cdu_pumps", "facility_pumps"]

MAX_TRAY_GROUPS = 6
PUMP_COUNTS = [2, 3]


class CduConfig(CamelModel):
    """The CDU + rack build the user assembles."""

    tray_groups: int = Field(5, ge=1, le=MAX_TRAY_GROUPS)
    pumps: int = Field(3, ge=2, le=3)          # 2 = N, 3 = N+1
    flow_setpoint_lpm: int = Field(340, ge=200, le=400)
    min_supply_c: float = Field(32, ge=15, le=45)
    policy: IrcPolicy = "coordinated"
    outage_policy: OutagePolicy = "hold-target"


ManifoldLayout = Literal["direct", "reverse"]
# How the manifold's total flow is set (DCI-068): the CDU's flow control at
# today's k^0.65 pump law ("flow"), or speed-controlled pumps on their
# curves, meeting the network ("curve").
ManifoldClosure = Literal["flow", "curve"]


class Manifold(CamelModel):
    """The rack manifold as a hydraulic network (DCI-068, ``manifold.py``).

    Absent (the default), the rack's coolant is one stream and every bank
    sees the same flow, as before. Present, the engine solves supply header,
    branches and return header every tick and each bank's silicon follows
    its own flow. Every default here is an estimate (``/api/manifold``)."""

    enabled: bool = True
    layout: ManifoldLayout = "reverse"
    header_d_mm: float = Field(47, ge=10, le=150)
    tap_pitch_m: float = Field(0.30, ge=0.02, le=2.0)
    k_tee: float = Field(0.3, ge=0, le=5)
    # Quick-disconnect pair + hoses + cold plates, at the design bank flow.
    branch_dp_kpa: float = Field(50, ge=1, le=300)
    # Per-bank multiplier on the branch resistance: 4 = a fouled plate, 9 =
    # a half-mated quick-disconnect. Index-aligned with the banks.
    branch_factor: list[Annotated[float, Ge(1), Le(100)]] = Field(
        default_factory=lambda: [1.0] * MAX_TRAY_GROUPS,
        min_length=MAX_TRAY_GROUPS, max_length=MAX_TRAY_GROUPS)
    # Balancing orifices set at commissioning for an even split (clean
    # branches, the starting bank count, the flow setpoint).
    balance: bool = False
    closure: ManifoldClosure = "flow"
    # Multiplies every header loss; 0 = a frictionless header (the
    # one-stream limit).
    header_scale: float = Field(1.0, ge=0, le=10)


class Strainer(CamelModel):
    """Model the CDU's strainer and the pressure gauges around it (TI-045,
    ``strainer.py``). Absent, the trace carries no pressure at all and is the
    trace from before the strainer existed; a ``set-strainer`` event turns
    the model on by itself."""

    # The strainer's resistance over its clean value at the start of the run.
    multiplier: float = Field(1.0, ge=1, le=20)


TankLocation = Literal["suction", "discharge"]


class LoopPressure(CamelModel):
    """Model the loop's absolute pressure (DCI-318, ``npsh.py``): the
    expansion tank, where it is piped, the site's altitude, and from them
    the pumps' suction pressure, NPSH and the pressure at the top of the
    rack. Absent, the trace carries none of it and is the trace from before
    it existed. Every default is an estimate (``/api/npsh``). The strainer
    is the strainer model's (TI-045): this adds no second one."""

    site_altitude_m: float = Field(0, ge=0, le=4000)
    # Loop pressure at the tank's tee when filled, gauge, at 20 °C.
    tank_fill_kpa_g: float = Field(150, ge=0, le=400)
    # Gas in the tank at fill.
    tank_gas_l: float = Field(25, ge=1, le=200)
    # Coolant in the loop (the twin's loop_volume_l constant is 200).
    loop_volume_l: float = Field(200, ge=20, le=2000)
    # Where the tank joins the loop: at the pump suction (upstream of the
    # strainer), or on the pump's discharge.
    tank_location: TankLocation = "suction"
    # Height of the return manifold's top above the tank's tee.
    high_point_m: float = Field(2.5, ge=0, le=6)
    # The run starts with the tank's gas charge already gone.
    charge_lost: bool = False


class Workload(CamelModel):
    """One dial: how hard the trays are computing."""

    util_pct: int = Field(100, ge=0, le=100)


class Environment(CamelModel):
    facility_supply_c: float = Field(17, ge=8, le=45)
    dew_point_c: float = Field(12, ge=2, le=28)
    # The most facility water the branch can deliver, as a percentage of the
    # design flow (the rated heat at the design rise). 100 = a healthy
    # branch; lower is a starved one (a shared header, a stuck valve).
    facility_flow_pct: float = Field(100, ge=10, le=100)
    # Fouling on the exchanger plates, as a percentage added to the clean
    # design resistance (1/UA₀). 0 = clean.
    hx_fouling_pct: float = Field(0, ge=0, le=400)
    # Ride-through (DCI-108). Facility water that keeps circulating through
    # this CDU after the chillers stop: for a hall serving N racks, this
    # rack's share. 0 = none, the coolant loop is on its own.
    facility_volume_l: float = Field(0, ge=0, le=20000)
    # How that water behaves: one well-mixed volume, or a tank that stays
    # layered and hands out its cold water first.
    tank: TankKind = "mixed"
    # Which pumps the UPS carries through a utility loss. Chillers are never
    # on it.
    ups: list[UpsLoad] = Field(
        default_factory=lambda: ["cdu_pumps", "facility_pumps"])


EventAction = Literal[
    "set-util",             # value = %
    "set-facility-supply",  # value = °C
    "set-dew-point",        # value = °C
    "set-min-supply",       # value = °C
    "set-facility-flow-cap",  # value = % of design facility flow, 10–100
    "set-fouling",          # value = % added to the clean resistance, 0–400
    "fail-pump",            # index 0–2
    "restore-pump",
    "add-tray-group",
    "remove-tray-group",
    "chiller-trip",         # value = restart estimate in s (optional)
    "utility-loss",         # as chiller-trip, and pumps not on the UPS stop
    "chiller-restore",
    "set-branch-fouling",   # index = bank, value = resistance multiplier (manifold)
    "set-strainer",         # value = strainer resistance over clean, 1–20
    # Loop pressure (DCI-318). The strainer pair are set-strainer by another
    # name: load = value× clean (4 if no value), clean = 1×.
    "lose-tank-charge",
    "restore-tank-charge",
    "load-strainer",
    "clean-strainer",
]


#: The climates shipped in ``climate_bins.json`` (DCI-079) and the spec's
#: synthetic one. ``tests/test_economizer.py`` checks the two lists agree.
StationId = Literal["synthetic", "phoenix", "london", "singapore", "stockholm"]


class EconomizerRequest(CamelModel):
    """Ask for the year view (DCI-079, ``economizer.py``): a dry cooler, a
    chiller trim and a year of hourly outdoor temperatures in 1 K bins."""

    # A station id from ``GET /api/economizer/stations``, or "synthetic"
    # (the spec's made-up normal climate, mean 12 °C, σ 8 K).
    station: StationId = "synthetic"
    # "setpoint": the facility supply the reader typed is what the CDU
    # needs. "derived": the warmest facility supply at which the CDU still
    # holds its coolant setpoint, from the exchanger's wide-open approach.
    mode: Literal["setpoint", "derived"] = "setpoint"
    # Heat the plant moves, kW. Default: the run's mean IT heat.
    heat_kw: float | None = Field(None, gt=0, le=100000)
    # Dry-cooler approach at design load, K (default: the constant).
    approach_k: float | None = Field(None, ge=0.5, le=20)
    # Facility-water rise across the exchanger, K. Default: the run's own.
    rise_k: float | None = Field(None, ge=0.5, le=30)
    # Chiller Carnot fraction (default: the constant).
    eta_c: float | None = Field(None, gt=0.05, le=0.9)


class SimEvent(CamelModel):
    """A timed intervention — interactivity kept deterministic so the
    engine stays pure and every run is reproducible."""

    at_s: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None


class Scenario(CamelModel):
    config: CduConfig = CduConfig()
    workload: Workload = Workload()
    environment: Environment = Environment()
    duration_s: int = Field(900, ge=10, le=7200)
    events: list[SimEvent] = Field(default_factory=list)
    # Opt-in physics (DCI-068, DCI-079). Absent, nothing changes, and the
    # scenario serialises exactly as it did before they existed.
    manifold: Manifold | None = None
    economizer: "EconomizerRequest | None" = None
    # Opt-in (TI-045): the strainer and the CDU's pressure gauges.
    strainer: Strainer | None = None
    # Opt-in (DCI-318): the expansion tank and the loop's absolute pressure.
    loop_pressure: LoopPressure | None = None

    @model_serializer(mode="wrap")
    def _drop_absent(self, handler):  # type: ignore[no-untyped-def]
        return _drop_none(handler(self), _SCENARIO_OPTIONAL)


# --- Validation rules ------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output -----------------------------------------------------

class SimState(CamelModel):
    """One sim tick; pure data the renderer consumes."""

    t: int
    # Heat.
    it_load_kw: float
    # Heat crossing the exchanger into facility water this tick.
    heat_removed_kw: float
    # Heat going into the coolant inventory (negative: coming out).
    # it_load_kw = heat_removed_kw + storage_kw on every tick.
    storage_kw: float = 0.0
    # The same ledger split into non-negative bands for the heat-flow
    # drawing: IT heat that went straight to facility water, IT heat going
    # into the coolant, and stored heat the coolant is giving back.
    # it_load = it_to_facility + storage_in;
    # heat_removed = it_to_facility + storage_out.
    it_to_facility_kw: float = 0.0
    storage_in_kw: float = 0.0
    storage_out_kw: float = 0.0
    hx_load_pct: float
    # Primary (facility) loop.
    fac_supply_c: float
    fac_return_c: float
    fac_flow_lpm: float
    # Secondary (rack) loop.
    sec_supply_c: float
    sec_return_c: float
    sec_flow_lpm: float
    # Coolant leaving the exchanger. Equal to the supply once the loop has
    # settled; during an upset the inventory between them is still catching up.
    hx_out_c: float = 0.0
    # The exchanger's cold-end gap: coolant out minus facility water in.
    approach_c: float
    # Its hot-end gap: coolant in (the return) minus facility water out.
    hot_end_gap_c: float = 0.0
    # Facility-side rise, valve position (% of design flow), whether the
    # valve is wide open against its limit, and that limit.
    fac_dt_c: float = 0.0
    fac_valve_pct: float = 0.0
    fac_valve_saturated: bool = False
    fac_flow_cap_pct: float = 100.0
    fouling_pct: float = 0.0
    # The exchanger's state: conductance at these flows, transfer units,
    # effectiveness.
    ua_kw_per_k: float = 0.0
    hx_ntu: float = 0.0
    hx_effectiveness: float = 0.0
    # Cold-plate resistance at this flow, K per kW of bank heat.
    r_chip_k_per_kw: float = 0.0
    # Where the supply is heading: the larger of the valve's target and
    # facility supply plus the wide-open approach at the current heat and
    # flows. Explain mode shows it beside the live reading.
    sec_supply_steady_c: float
    pump_speed_pct: float
    pumps_alive: int
    pump_power_kw: float
    # Rack / IRC.
    groups_present: int
    groups_online: int
    # Per-bank status, index-aligned with the map's tray regions.
    bank_status: list[Literal["absent", "online", "tripped"]]
    trips: int
    cap_pct: float
    capping: bool
    chip_temp_c: float
    # Where the lagged silicon reading is heading, given the current supply.
    chip_steady_c: float
    # Heat carried since t=0, the running total behind Summary.delivered_kwh.
    delivered_kwh: float
    # Condensation guard.
    dew_margin_c: float
    floor_active: bool
    # Ride-through (DCI-108). All of it is inert until a chiller-trip or
    # utility-loss event: facility_cooling stays True and the rest None.
    facility_cooling: bool = True
    # False once a utility loss has stopped facility pumps that are not on
    # the UPS.
    facility_pumps_on: bool = True
    # The facility water this CDU is drawing after the chillers stopped (the
    # mixed volume's temperature, or the layer at a stratified tank's
    # outlet), and the heat held in that water above 0 °C.
    facility_water_c: float | None = None
    facility_stored_kj: float | None = None
    # Closed-form seconds left, at this tick's heat, until settled silicon
    # reaches its target, and until the facility water passes the CDU's
    # rated inlet limit. None when not in an outage or when it never happens.
    ride_through_s: float | None = None
    rated_left_s: float | None = None
    # Heat the loops can still take before silicon reaches its target.
    heat_budget_kj: float | None = None
    # Work done since the chillers stopped, in seconds of uncapped running.
    work_full_s: float | None = None
    # Region id → temperature for the loop map (keys must exist in the
    # anatomy — asserted in tests).
    region_temps: dict[str, float]
    # The manifold (DCI-068); absent unless the scenario carries one. Per
    # bank, index-aligned with bank_status: flow, coolant leaving the
    # bank's plates, settled silicon.
    bank_flow_lpm: list[float] | None = None
    bank_outlet_c: list[float] | None = None
    bank_chip_c: list[float] | None = None
    # Supply inlet to return outlet across the manifold, and its
    # hydraulic power (Δp × flow).
    manifold_dp_kpa: float | None = None
    manifold_hydraulic_w: float | None = None
    # Header-to-branch ratio ε at this flow and bank count.
    manifold_epsilon: float | None = None
    # The present bank with the least flow, and the online bank with the
    # hottest silicon.
    worst_bank: int | None = None
    hottest_bank: int | None = None
    # 100 × (max − min) / mean of the present banks' flows.
    flow_spread_pct: float | None = None
    # The strainer model (TI-045); absent unless it is on. Drop across the
    # strainer, across the rest of the CDU's path (exchanger coolant side and
    # piping), and the head the pumps make around the whole loop.
    strainer_dp_kpa: float | None = None
    hx_dp_kpa: float | None = None
    pump_head_kpa: float | None = None
    # Loop pressure (DCI-318); absent unless the scenario carries
    # ``loopPressure``. Gauge pressure at the tank's tee, absolute pressure
    # at the pumps' inlet, the coolant's vapour pressure at the return
    # temperature, NPSH available and needed (per running pump, measured
    # shape; and the pure flow-squared law as an upper bound), their ratio
    # at the flow the controller asked for, and whether that is below 1.
    tank_kpa_g: float | None = None
    suction_kpa_abs: float | None = None
    vapour_kpa: float | None = None
    npsha_m: float | None = None
    npshr_m: float | None = None
    npshr_quadratic_m: float | None = None
    npsh_ratio: float | None = None
    cavitating: bool | None = None
    # The flow the pumps were held to by cavitation this tick (None when
    # they were not).
    npsh_limited_lpm: float | None = None
    # Absolute pressure at the top of the return manifold, the room's, and
    # whether the top is below the room (vents and seals then draw air in).
    high_point_kpa_abs: float | None = None
    high_point_below_room: bool | None = None
    room_kpa_abs: float | None = None

    @model_serializer(mode="wrap")
    def _drop_absent(self, handler):  # type: ignore[no-untyped-def]
        return _drop_none(handler(self), _SIMSTATE_OPTIONAL)


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_it_kw: float
    steady_it_kw: float
    peak_chip_c: float
    min_cap_pct: float
    capped_seconds: int
    trips: int
    delivered_kwh: float
    # Ride-through (DCI-108); None / False on a run with no outage. The two
    # closed-form times are read at the moment the chillers stop; the two
    # "at" times are what the trace then did (seconds after the stop; None
    # if the limit was not reached before the plant came back or the run
    # ended).
    ride_through_min: float | None = None
    rated_min: float | None = None
    silicon_target_at_s: int | None = None
    facility_limit_at_s: int | None = None
    silicon_trip_at_s: int | None = None
    work_full_s: float | None = None
    tripped: bool = False
    # The year view (DCI-079), when the scenario asks for it.
    economizer: "EconomizerYear | None" = None

    @model_serializer(mode="wrap")
    def _drop_absent(self, handler):  # type: ignore[no-untyped-def]
        return _drop_none(handler(self), _SUMMARY_OPTIONAL)


class EconomizerPoint(CamelModel):
    t_req_c: float
    chiller_off_h: float
    chiller_mwh: float


class EconomizerYear(CamelModel):
    """One year of bins through a dry cooler and a chiller trim."""

    station: str
    station_name: str
    # Where the hours came from, shown beside the chart.
    source: str
    period: str
    hours: float
    mode: Literal["setpoint", "derived"]
    t_req_c: float
    heat_kw: float
    approach_k: float           # the dry cooler's, at this heat
    rise_k: float
    eta_c: float
    chiller_off_h: float
    trim_h: float
    full_chiller_h: float
    chiller_mwh: float
    # Hours the facility water would run below the room dew point + 2 K.
    dew_risk_h: float
    dew_point_c: float
    warmest_bin_c: float
    # Chiller-off hours and chiller energy against the required supply,
    # 10 to 45 °C in 1 K steps.
    curve: list[EconomizerPoint]


Summary.model_rebuild()
Scenario.model_rebuild()


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow and TraceCharts components draw.
    viz: Viz | None = None


# --- Loop map (the anatomy of a cooling loop) ------------------------------

RegionKind = Literal[
    "facility", "pipe", "hx", "pump", "controller", "manifold", "tray",
]


class LoopRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class LoopMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[LoopRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ----------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: CduConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


class GuidedScenario(CamelModel):
    """A scripted walkthrough: sets the scenario, narrates what to watch,
    and ends with a question the user can verify by experiment."""

    id: str
    title: str
    narration: list[str]
    question: str
    # The worked answer, revealed on request. Every number in it is read
    # off this scenario's own trace and pinned in tests/test_model_data.py.
    answer: str = ""
    scenario: Scenario


class Explain(CamelModel):
    """Explain-mode content: the equation behind a readout, with
    placeholders the frontend substitutes with live values."""

    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str


# --- Coolant inventory and slow leaks (DCI-123) ------------------------------------

class LeakRequest(CamelModel):
    """One day-scale run of the leak bench (``inventory.py``): a seeded load
    pattern, a leak, and the four detectors watching the tank's pressure."""

    # Starting rate at 2.0 bar(g); it falls as √p. 0 = no leak.
    leak_ml_min: float = Field(0.2, ge=0, le=30)
    leak_start_h: float = Field(80, ge=0, le=300)
    days: int = Field(16, ge=2, le=21)
    seed: int = Field(1, ge=0, le=100000)
    # Add hose compliance, a transit lag, sensor drift and post-fill
    # degassing to the truth (the detectors' own model leaves them out).
    realistic: bool = False


class LeakDetectorResult(CamelModel):
    id: str
    label: str
    threshold_ml: float
    min_rate_ml_min: float
    # Hours after the leak started when D first crossed h; None = never.
    alarm_h: float | None
    # Hours into the run of the first crossing before the leak (a false
    # alarm); None = none.
    false_alarm_h: float | None


class LeakPoint(CamelModel):
    t_h: float
    util_pct: float
    pressure_barg: float
    tank_liquid_l: float
    leaked_l: float
    # The statistic D per detector, mL (None until the windows fill).
    stat_ml: list[float | None]
    margin_now_l: float
    margin_cold_l: float
    margin_full_l: float


class LeakStateRow(CamelModel):
    state: str
    mean_coolant_c: float
    pressure_barg: float
    tank_liquid_l: float
    dv_dp_l_per_bar: float


class LeakRun(CamelModel):
    request: LeakRequest
    detectors: list[LeakDetectorResult]
    f_hat: float
    # Every 10 minutes.
    series: list[LeakPoint]
    alarm_liquid_l: float
    # Truth: hours after the leak started when each margin reached zero.
    cold_zero_h: float | None
    full_zero_h: float | None
    states: list[LeakStateRow]
