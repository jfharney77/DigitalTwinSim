"""Data models for the R760 power & thermal simulator twin.

Same conventions as the other twins: snake_case in Python, camelCase over
the wire. The twist versus every earlier twin: the trace is not a fixed
narrative — ``POST /api/simulate`` takes a ``Scenario`` (configuration,
workload, environment, timed events) and returns the deterministic
timestepped trace the physics engine computes, the ``DellAlienware``
twin's pattern generalized. The frontend owns only the playback clock.

Scope framing from the spec (§1): this is a simplified, legible physics
model — correct *relationships and orders of magnitude*, not CFD and not
exact numbers. Every constant lives in ``constants.py`` with a source
field, and readouts derived from estimates are badged in the UI.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer, model_validator

from twinkit.models import CamelModel


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration (spec §3) ---------------------------------------------

Heatsink = Literal["standard", "high-performance"]
FanKit = Literal["standard", "gold"]
Chassis = Literal["12x3.5", "24x2.5", "16xE3.S"]
Redundancy = Literal["1+0", "1+1"]
# DCI-065. "shared": both supplies of a 1+1 pair carry half the load each.
# "hot-spare": Dell's hot spare feature, one supply carries the whole load
# and the other sleeps until the load passes the wake threshold.
PsuMode = Literal["shared", "hot-spare"]
PsuId = Literal["psu-a", "psu-b"]
PsuStatus = Literal["active", "asleep", "failed", "off"]
# DCI-098. "integral": the suite's fan law, rpm += kp × error every tick
# (an integral controller; it rings). "pi": a PI controller whose gain is
# scheduled on the plant gain the engine computes at the current speed.
# "pi-fixed": the same PI with one fixed gain, no plant model.
FanController = Literal["integral", "pi", "pi-fixed"]

CPU_TDP_TIERS = [125, 150, 185, 205, 250, 270, 300, 330, 350]
PSU_CAPACITIES = [800, 1100, 1400, 2400]
DIMM_COUNTS = [8, 16, 24, 32]


class ServerConfig(CamelModel):
    sockets: int = Field(2, ge=1, le=2)
    cpu_tdp_w: int = Field(250, ge=0)  # one of CPU_TDP_TIERS (validated as a rule)
    heatsink: Heatsink = "high-performance"
    fan_kit: FanKit = "standard"
    dimms: int = Field(16, ge=0)  # one of DIMM_COUNTS
    chassis: Chassis = "24x2.5"
    drives: int = Field(8, ge=0)  # populated front-bay drives
    gpus_double_wide: int = Field(0, ge=0, le=2)
    accels_single_wide: int = Field(0, ge=0, le=6)
    io_card_w: int = Field(25, ge=0, le=100)
    psu_count: int = Field(2, ge=1, le=2)
    psu_capacity_w: int = Field(1400, ge=1)  # one of PSU_CAPACITIES
    redundancy: Redundancy = "1+1"
    # Hot spare (DCI-065). Only meaningful with two supplies in 1+1; in any
    # other build the engine ignores it and validation says so.
    psu_mode: PsuMode = "shared"
    primary_psu: PsuId = "psu-a"   # the supply that stays active
    # Wall draw of the sleeping supply. Dell publishes no figure; the
    # default is the constant ``psu_sleep_w`` (0, an estimate) and the
    # range lets a reader see how few watts cancel the saving.
    psu_sleep_w: float = Field(0.0, ge=0, le=20)
    # Fan loop (DCI-098). The default is the controller every earlier trace
    # was computed with. The two lags are illustrative: a first-order lag
    # on the temperature the controller reads, and one on the fans'
    # response to a new speed command. 0 means none.
    fan_controller: FanController = "integral"
    sensor_lag_s: float = Field(0.0, ge=0, le=10)
    fan_lag_s: float = Field(0.0, ge=0, le=10)

    @model_serializer(mode="wrap")
    def _omit_default_hot_spare(self, handler):
        """A build that leaves all three hot-spare settings at their
        defaults serializes exactly as it did before they existed, so every
        preset, guided scenario, lab start and prebaked request body that
        predates DCI-065 is byte-identical. Set any one and all three are
        written. Reading accepts both forms."""
        data = handler(self)
        if (self.psu_mode == "shared" and self.primary_psu == "psu-a"
                and self.psu_sleep_w == 0):
            for key in ("psu_mode", "primary_psu", "psu_sleep_w",
                        "psuMode", "primaryPsu", "psuSleepW"):
                data.pop(key, None)
        # The fan-loop settings (DCI-098) follow the same rule, as a group.
        if (self.fan_controller == "integral" and self.sensor_lag_s == 0
                and self.fan_lag_s == 0):
            for key in ("fan_controller", "sensor_lag_s", "fan_lag_s",
                        "fanController", "sensorLagS", "fanLagS"):
                data.pop(key, None)
        return data


class Workload(CamelModel):
    """Utilization dials, each 0–100 (spec §4)."""

    cpu_pct: int = Field(0, ge=0, le=100)
    mem_pct: int = Field(0, ge=0, le=100)
    storage_pct: int = Field(0, ge=0, le=100)
    gpu_pct: int = Field(0, ge=0, le=100)


# DCI-078. "fixed": recirculation is the dial ``recirculation_pct``, as it
# always was. "aisle": the dial is ignored and recirculation comes out of a
# contained cold aisle's pressure and flow balance (twinkit/aisle.py), with
# this server as the representative of a row of identical ones.
RecirculationMode = Literal["fixed", "aisle"]

# Defaults of the aisle settings. Kept equal to the constants of the same
# meaning in constants.py (asserted in tests/test_aisle_mode.py).
AISLE_DEFAULTS = {"row_servers": 20, "supply_ratio": 1.0, "leak_area_m2": 0.03}


# DCI-283. What the room's cooling plant leaves running on the UPS when it
# stops: nothing, the cooling units' fans, or the fans and the chilled-water
# pumps. The chiller itself is never on the UPS.
OnUps = Literal["none", "fans", "fans-and-pumps"]
# What stands behind the room's surfaces: a conducting slab of concrete or
# plasterboard, a sink that never warms (optimistic), or nothing.
EnvelopeKind = Literal["concrete", "gypsum", "fixed", "none"]


class RoomSettings(CamelModel):
    """The room the row stands in, and one loss of cooling (DCI-283).
    ``POST /api/ridethrough`` reads all of it. The engine reads the room
    (volume, envelope, water, ``on_ups``) only in a run that has a
    ``cooling-stop`` event, and never ``stop_at_s`` / ``restart_after_s``:
    a scenario with a room and no such event simulates exactly as it does
    without. Every default is an estimate
    (``room_constants.ROOM_CONSTANTS``)."""

    volume_m3: float = Field(72.0, ge=20, le=5000)
    envelope_m2: float = Field(108.0, ge=0, le=10000)
    envelope: EnvelopeKind = "concrete"
    coil_water_l: float = Field(50.0, ge=5, le=1000)
    loop_water_m3: float = Field(0.5, ge=0, le=20)
    on_ups: OnUps = "none"
    # The cooling stops this many seconds into the run and comes back
    # ``restart_after_s`` later (None: it does not come back).
    stop_at_s: int = Field(120, ge=30, le=7000)
    restart_after_s: int | None = Field(600, ge=30, le=7200)


# DCI-320: the density of the air the fans move. "constant" is the 1.2 kg/m³
# less 9 % per 1,000 m every earlier trace used; "ideal-gas" is
# twinkit.air.density at the site's standard pressure and the temperature the
# server breathes.
AirModel = Literal["constant", "ideal-gas"]


class Environment(CamelModel):
    inlet_c: float = Field(22, ge=15, le=45)
    altitude_m: int = Field(0, ge=0, le=3000)
    recirculation_pct: int = Field(0, ge=0, le=100)
    blocked_intake_pct: int = Field(0, ge=0, le=100)
    # Contained-aisle balance (DCI-078). In "aisle" mode ``inlet_c`` is the
    # cooling units' supply temperature.
    recirculation_mode: RecirculationMode = "fixed"
    # Servers the aisle feeds, all running what this one runs.
    row_servers: int = Field(20, ge=1, le=80)
    # Cooling-unit supply as a fraction of what the row's fans move flat out
    # in free air (every fan at 100% rpm, no impedance, no aisle pressure).
    # At 1 or more the aisle can never be starved.
    supply_ratio: float = Field(1.0, ge=0.2, le=1.3)
    # One equivalent orifice for every gap in the containment, m².
    leak_area_m2: float = Field(0.03, ge=0.0, le=0.5)
    # The room and one loss of cooling (DCI-283). None: no room, and the
    # key is left off the wire.
    room: RoomSettings | None = None
    # Left off the wire on "constant", like the settings above.
    air_model: AirModel = "constant"

    @model_serializer(mode="wrap")
    def _omit_default_aisle(self, handler):
        """An environment that leaves all four aisle settings at their
        defaults serializes exactly as it did before they existed, so every
        guided scenario, lab start and prebaked body that predates DCI-078
        is byte-identical. Set any one and all four are written."""
        data = handler(self)
        if (self.recirculation_mode == "fixed"
                and self.row_servers == AISLE_DEFAULTS["row_servers"]
                and self.supply_ratio == AISLE_DEFAULTS["supply_ratio"]
                and self.leak_area_m2 == AISLE_DEFAULTS["leak_area_m2"]):
            for key in ("recirculation_mode", "row_servers", "supply_ratio",
                        "leak_area_m2", "recirculationMode", "rowServers",
                        "supplyRatio", "leakAreaM2"):
                data.pop(key, None)
        # DCI-283: an environment with no room serializes as it did before.
        if self.room is None:
            data.pop("room", None)
        if self.air_model == "constant":
            data.pop("air_model", None)
            data.pop("airModel", None)
        return data


EventAction = Literal[
    "set-workload",   # swap the workload dials mid-run
    "kill-fan",       # index 0–5
    "restore-fan",
    "kill-psu",       # one PSU fails
    "set-inlet",      # value = °C
    "set-recirculation",  # value = %
    "set-blocked-intake",  # value = %
    "set-supply-ratio",   # value = fraction of the row's free-air flow (aisle mode)
    "set-leak-area",      # value = m² (aisle mode)
    "set-power-cap",      # value = wall watts; absent or 0 removes the cap
    # DCI-283. The room's cooling plant stops; index 0 nothing, 1 the
    # cooling units' fans, 2 fans and pumps left on the UPS (absent: the
    # room's ``on_ups``). From then on the room's air is the inlet.
    "cooling-stop",
    "cooling-start",      # the chiller restarts and ramps back
]


#: The setting each event overwrites mid-run: its value keeps that setting's range.
#: A room that loses its cooling goes past the 45 °C a server may start in.
INLET_EVENT_C = (-40.0, 100.0)
EVENT_SETS = {
    "set-recirculation": "recirculation_pct",
    "set-blocked-intake": "blocked_intake_pct",
    "set-supply-ratio": "supply_ratio",
    "set-leak-area": "leak_area_m2",
}


class SimEvent(CamelModel):
    """A timed intervention — the spec's interactive dials, made
    deterministic so the engine stays pure and the trace reproducible."""

    at_s: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None
    workload: Workload | None = None

    @model_validator(mode="after")
    def _value_in_range(self):
        if self.value is None:
            return self
        if self.action == "set-inlet":
            low, high = INLET_EVENT_C
        elif self.action in EVENT_SETS:
            limits = Environment.model_fields[EVENT_SETS[self.action]].metadata
            low = next(m.ge for m in limits if hasattr(m, "ge"))
            high = next(m.le for m in limits if hasattr(m, "le"))
        else:
            return self
        if not low <= self.value <= high:
            raise ValueError(f"{self.action} takes a value from {low} to {high}")
        return self


class Scenario(CamelModel):
    config: ServerConfig = ServerConfig()
    workload: Workload = Workload()
    environment: Environment = Environment()
    duration_s: int = Field(600, ge=10, le=7200)
    events: list[SimEvent] = Field(default_factory=list)
    # TI-104. A cap on wall (AC) watts, met by slowing processors and GPUs.
    # None: no cap, and the key is left off the wire.
    power_cap_w: float | None = Field(None, ge=100, le=5000)

    @model_serializer(mode="wrap")
    def _omit_unset_cap(self, handler):
        """A scenario with no cap serializes exactly as it did before the
        cap existed, so every guided scenario, lab start and prebaked body
        that predates TI-104 is byte-identical."""
        data = handler(self)
        if self.power_cap_w is None:
            for key in ("power_cap_w", "powerCapW"):
                data.pop(key, None)
        return data


# --- Validation rules (spec §6) -------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

class SimState(CamelModel):
    """One sim tick; pure data the renderer consumes."""

    t: int
    powered_on: bool
    # Component DC powers (W). Their sum is dc_power_w — asserted every
    # tick in the tests: the power-balance identity.
    cpu_power_w: float
    gpu_power_w: float
    dimm_power_w: float
    drive_power_w: float
    io_power_w: float
    platform_power_w: float
    fan_power_w: float
    dc_power_w: float
    # Wall side.
    ac_power_w: float
    psu_efficiency: float
    psu_load_pct: float
    alive_psus: int
    # Airflow & thermals.
    fan_rpm_pct: float
    alive_fans: int
    airflow_cfm: float
    # Mass flow behind the CFM figure (altitude-derated), and the heat the
    # air is actually carrying this tick. air_heat_w equals dc_power_w at
    # steady state and lags it while thermal masses warm up.
    mass_flow_kgps: float = 0.0
    air_heat_w: float = 0.0
    cpu_util_pct: float = 0.0
    # True while the 60 s turbo window lifts CPU power above rated TDP.
    cpu_boosting: bool = False
    inlet_effective_c: float
    cpu_temp_c: float
    gpu_temp_c: float
    drive_temp_c: float
    exhaust_c: float
    delta_t_c: float
    # Protective state.
    cpu_throttling: bool
    gpu_throttling: bool
    perf_lost_pct: float
    # Region id → temperature, for the chassis coloring. Keys must exist
    # in the anatomy (asserted in tests).
    region_temps: dict[str, float]


class SpareSimState(SimState):
    """A tick of a build with hot spare configured (two supplies, 1+1,
    ``psu_mode="hot-spare"``). A shared-mode run never emits these fields,
    so its trace is byte-for-byte what it was before hot spare existed."""

    # False while one supply sleeps; True when both carry load, and after
    # a failure has left nothing to sleep.
    spare_awake: bool
    # Load on each supply as a percentage of its own rating: [PSU 1, PSU 2].
    psu_loads_pct: list[float]
    # What each supply is doing: [PSU 1, PSU 2].
    psu_status: list[PsuStatus]


class AisleSimState(SimState):
    """A tick of a run with ``recirculation_mode="aisle"`` (DCI-078). A
    fixed-mode run never emits these fields, so its trace is byte-for-byte
    what it was before the aisle existed. The aisle is a lumped single-
    pressure model of the row, not CFD."""

    # Cold-aisle static pressure relative to the hot side, Pa. Negative:
    # the servers pull more than the cooling units supply.
    aisle_pressure_pa: float
    # Share of the servers' intake that is their own exhaust, percent.
    recirc_pct: float
    # Row-level flows, m³/s: hot air leaking into the aisle, cold air
    # leaking out of it unused, the supply, and what the servers pull.
    recirc_m3s: float
    bypass_m3s: float
    aisle_supply_m3s: float
    aisle_server_m3s: float
    # More than one stable fan speed for these settings: which one the row
    # sits at depends on how it got there.
    aisle_bistable: bool


class SpareAisleSimState(SpareSimState, AisleSimState):
    """Hot spare and the aisle together: both sets of fields."""


class CappedSimState(SimState):
    """A tick of a run that has a power cap, set on the scenario or by a
    ``set-power-cap`` event (TI-104). A run without one never emits these
    fields, so its trace is byte-for-byte what it was before the cap."""

    # The wall-watt cap in force; None on ticks before or after it.
    power_cap_w: float | None
    # Share of the processor and GPU power (after thermal throttling) that
    # the cap is holding back, percent. Fans, drives and memory are never
    # held back.
    cap_clamp_pct: float
    # Cap minus wall watts: negative is the excess over the cap.
    cap_headroom_w: float | None
    # Over the cap with processors and GPUs already down at idle power.
    cap_unmet: bool


class CappedSpareSimState(SpareSimState, CappedSimState):
    """A power cap and hot spare together."""


class CappedAisleSimState(AisleSimState, CappedSimState):
    """A power cap and the aisle together."""


class CappedSpareAisleSimState(SpareAisleSimState, CappedSimState):
    """A power cap, hot spare and the aisle together."""


# DCI-283. A run with a ``cooling-stop`` event carries the room on every
# tick. Every other run never emits these fields.
CoolingState = Literal["running", "stopped", "restarted"]


class RoomSimState(SimState):
    """A tick of a run in which the room's cooling stops (DCI-283). The
    room is the lumped model of ``twinkit.roomthermal``: before the stop it
    is held at its steady state, after it the room's air is this server's
    supply air. Every room constant is an estimate."""

    room_air_c: float
    metal_c: float
    coil_water_c: float
    loop_water_c: float
    cooling: CoolingState
    # What the outage leaves running on the UPS.
    cooling_on_ups: OnUps
    # Seconds until the room's air reaches the next line (ASHRAE
    # recommended, A1, A2, the inlet power-off) at this tick's rate of
    # rise; None while it is not rising or is over every line.
    ride_through_s: float | None


class RoomSpareSimState(SpareSimState, RoomSimState):
    """The room and hot spare."""


class RoomAisleSimState(AisleSimState, RoomSimState):
    """The room and the aisle."""


class RoomSpareAisleSimState(SpareAisleSimState, RoomSimState):
    """The room, hot spare and the aisle."""


class RoomCappedSimState(CappedSimState, RoomSimState):
    """The room and a power cap."""


class RoomCappedSpareSimState(CappedSpareSimState, RoomSimState):
    """The room, a power cap and hot spare."""


class RoomCappedAisleSimState(CappedAisleSimState, RoomSimState):
    """The room, a power cap and the aisle."""


class RoomCappedSpareAisleSimState(CappedSpareAisleSimState, RoomSimState):
    """The room, a power cap, hot spare and the aisle."""


#: The room's version of each tick class the engine can emit.
ROOM_STATE: dict[type, type] = {
    SimState: RoomSimState,
    SpareSimState: RoomSpareSimState,
    AisleSimState: RoomAisleSimState,
    SpareAisleSimState: RoomSpareAisleSimState,
    CappedSimState: RoomCappedSimState,
    CappedSpareSimState: RoomCappedSpareSimState,
    CappedAisleSimState: RoomCappedAisleSimState,
    CappedSpareAisleSimState: RoomCappedSpareAisleSimState,
}


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_dc_w: float
    peak_ac_w: float
    steady_dc_w: float
    steady_cpu_temp_c: float
    throttle_seconds: int
    shutdown: bool
    shutdown_reason: str = ""


class SimResponse(CamelModel):
    validations: list[Validation]
    # Hot-spare ticks first: a union is serialized by the instance's own
    # type, so a SpareSimState keeps its extra fields on the wire.
    trace: list[
        RoomCappedSpareAisleSimState | RoomCappedSpareSimState
        | RoomCappedAisleSimState | RoomCappedSimState
        | RoomSpareAisleSimState | RoomSpareSimState | RoomAisleSimState
        | RoomSimState
        | CappedSpareAisleSimState | CappedSpareSimState | CappedAisleSimState
        | CappedSimState
        | SpareAisleSimState | SpareSimState | AisleSimState | SimState
    ]
    log: list[LogEntry]
    summary: Summary


# --- Illustrative air field (DCI-010) --------------------------------------

class AirKernel(CamelModel):
    """The unit-rise shapes for one set of dead fans: ``shapes[s]`` is
    source ``s``'s field, row-major, ``rows * cols`` values."""

    dead_fans: list[int]
    flow_shares: list[float]
    shapes: list[list[float]]


class AirFrame(CamelModel):
    """One tick: cell temperature = inlet_c + sum_s rise_k[s] * shape[s]."""

    t: int
    kernel: int
    inlet_c: float
    rise_k: list[float]


class AirFieldResponse(CamelModel):
    label: str
    note: str
    cols: int
    rows: int
    width: float
    height: float
    sources: list[str]
    row_fan: list[int]
    kernels: list[AirKernel]
    frames: list[AirFrame]


# --- Chassis map (geometry reused from the R760 power-on twin) ------------

RegionKind = Literal[
    "storage", "cooling", "memory", "cpu", "gpu", "io", "power", "management",
]


class ThermalRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class ChassisMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ThermalRegion]
    overview: str
    # The honesty note — what this model leaves out. Served from here so it
    # carries reading levels like every other block of prose, instead of
    # sitting in the frontend at one fixed register.
    limitations: str = ""
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer (spec §4, §7, §8) ---------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: ServerConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


class GuidedScenario(CamelModel):
    """A scripted walkthrough (spec §8): sets the scenario, narrates what
    to watch, and ends with a question the user can verify by experiment."""

    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario


class Explain(CamelModel):
    """Explain-mode content (spec §8): the equation behind a readout, with
    placeholders the frontend substitutes with live values."""

    id: str
    title: str
    equation: str          # e.g. "P = idle + (TDP − idle) × util^1.4"
    inputs: list[str]      # causal-chain labels, in order
    explanation: str       # leveled prose


# --- Fan loop comparison (DCI-098) ------------------------------------------

class FanLoopRun(CamelModel):
    """One scenario run under one fan controller, cut down to what the
    comparison draws: fan speed and CPU temperature per tick, plus totals."""

    controller: FanController
    fan_rpm_pct: list[float]
    cpu_temp_c: list[float]
    reversals: int            # changes of fan-speed direction larger than 0.05 points
    fan_energy_kj: float
    peak_cpu_c: float
    throttle_s: int
    shutdown: bool
    # Last tick at which fan speed was more than 1 point from its final
    # value: when the loop stopped moving.
    settled_at_s: int


class LoopMargin(CamelModel):
    """Continuous-time loop margins at one operating point."""

    controller: FanController
    lags: str                 # "none" or "2 s + 3 s"
    gain: float               # kp (integral) or Kc (PI), % rpm per K
    crossover_rad_s: float
    phase_margin_deg: float
    gain_margin_db: float | None
    stable: bool


class FanLoopPrediction(CamelModel):
    """What the integral loop's equations predict, from the engine's own
    plant gain at the integral run's last tick."""

    at_s: int
    fan_rpm_pct: float
    plant_gain_k_per_pct: float     # ĝ = −∂T_ss/∂rpm
    kp: float
    tau_s: float
    pole_modulus: float             # √(1 − DT/τ), whatever kp is
    period_s: float | None
    damping_ratio: float
    envelope_settle_s: float        # 2 % settling time of the ring's envelope
    real_pole_gain_bound: float     # largest kp·g with no ringing at all
    measured_period_s: float | None # from the integral run, after the last event
    margins: list[LoopMargin]


class FanLoopResponse(CamelModel):
    scenario: Scenario
    runs: list[FanLoopRun]
    prediction: FanLoopPrediction
    note: str


# --- The room when the cooling stops (DCI-283) ------------------------------

class RoomNumbers(CamelModel):
    """The room as the model sees it, from the settings and the estimates."""

    racks: int
    air_kj_per_k: float
    metal_kj_per_k: float
    metal_w_per_k: float
    coil_kj_per_k: float
    loop_kj_per_k: float
    coil_w_per_k: float
    pump_w_per_k: float
    envelope_w_per_k: float       # film × area: what a surface that never warmed would take
    coil_water_c: float           # before the event
    loop_water_c: float           # before the event


class RoomLine(CamelModel):
    id: str
    label: str
    temp_c: float


class RoomCrossing(CamelModel):
    line: str
    # Seconds after the cooling stopped; None: not reached.
    after_s: float | None


class RoomServerResponse(CamelModel):
    """What the engine's server did when its inlet followed the room's air."""

    throttle_after_s: int | None
    shutdown_after_s: int | None
    shutdown_reason: str
    peak_fan_rpm_pct: float
    peak_row_heat_w: float


class RideThroughVariant(CamelModel):
    on_ups: OnUps
    # One value per second of the run.
    air_c: list[float]
    metal_c: list[float]
    coil_water_c: list[float]
    loop_water_c: list[float]
    row_heat_w: list[float]
    # Seconds until the air reaches the next line at its present rate of
    # rise; None while it is not rising or is over every line.
    ride_through_s: list[float | None]
    peak_air_c: float
    peak_after_s: int
    # In this run, with its restart and the servers' own response.
    crossings: list[RoomCrossing]
    # With no restart and the row's heat held at its pre-event value.
    unbroken: list[RoomCrossing]
    server: RoomServerResponse
    # Largest change in the air between the last two passes of the room
    # and the engine, K: how well the two agree.
    coupling_residual_k: float


class RoomSensitivity(CamelModel):
    """Time to the 35 °C line, unbroken, with one estimate moved."""

    id: str
    label: str
    low: str
    high: str
    low_s: float | None
    high_s: float | None


class RideThroughResponse(CamelModel):
    scenario: Scenario
    settings: RoomSettings
    row_servers: int
    server_heat_w: float
    row_heat_w: float
    supply_c: float
    stop_at_s: int
    restart_at_s: int | None
    room: RoomNumbers
    lines: list[RoomLine]
    variants: list[RideThroughVariant]
    # The selected variant's time to 35 °C: base, and the shortest and
    # longest any one moved estimate gives.
    base_s: float | None
    shortest_s: float | None
    longest_s: float | None
    sensitivity: list[RoomSensitivity]
    # Smallest loop that keeps the air under the recommended line through
    # this restart with fans and pumps on the UPS; None with no restart or
    # if no loop up to 20 m³ does it.
    min_loop_m3: float | None
    # The selected variant as a scenario the simulator can play: the room's
    # air as timed set-inlet events.
    coupled_scenario: Scenario
    constants: dict[str, Constant]
    note: str
