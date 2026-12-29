"""Data models for the PowerEdge XR rugged-edge physics simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire; ``POST /api/simulate`` takes a ``Scenario`` and returns the
deterministic timestepped trace (the R760Thermal pattern — this app is
deliberately its closest cousin).

The personality difference is the environment. The R760 lives in a data
hall with a 15–45 °C inlet slider; the XR-series lives on rooftops, in
cell-site cabinets, and in vehicles, so the sliders unlock to hostile
ranges: −25…65 °C inlet, dust classes that foul the filter over
sim-months, vibration exposure, and a single-phase feed that browns out.
Correct relationships and orders of magnitude, not CFD — every constant
in ``constants.py`` carries a source, and estimates say so.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel


# --- Constants (served to the UI so there is no second copy) -------------

class Constant(CamelModel):
    value: float
    unit: str
    source: str
    estimated: bool
    blurb: str


# --- Configuration ---------------------------------------------------------

Platform = Literal["xr8000", "xr4000", "xr7620"]
# PowerEdge XR7620 only (DCI-107). Which side the chassis is cabled from
# picks the restriction tables; the double-width card and the optics are
# rows in them. See ``xr7620_rules.py`` for what was and was not verified.
Access = Literal["front", "rear"]
GpuModel = Literal["a30", "a100", "a800", "intel-300", "l40s"]
Optics = Literal["none", "qsfp70", "qsfp85", "sfp"]
StorageMedia = Literal["e3s", "u2-nvme", "micron-7400-480", "micron-7400-960"]
DriveType = Literal["ssd", "hdd"]
ThermalConfig = Literal["standard", "extended"]
Redundancy = Literal["1+0", "1+1"]
# TI-042: the AC line, or a cell-site -48 V DC battery behind a cable.
Feed = Literal["ac", "dc48"]

# CPU TDP tiers per platform. XR8000 sleds (XR8610t/XR8620t) take one
# 4th/5th Gen Xeon Scalable part; the XR8000 Technical Guide lists
# 125–205 W SKUs with a 205 W platform maximum (4509Y 125 W, 4510/4514Y
# 150 W, 6403N/6421N 185 W, 6433N/6438N 205 W) — so those four classes are
# sourced. The XR4000's sleds take one Xeon D; its wattage classes are
# modeled, not taken from a Dell table.
PLATFORM_TDP_TIERS: dict[str, list[int]] = {
    "xr8000": [125, 150, 185, 205],
    "xr4000": [65, 80, 100, 122],
    # The XR7620 takes two Xeon Scalable processors. These are the wattages
    # DCI-107 quotes from its technical guide (Silver 4509Y 125 W, a 165 W
    # part, Gold 6526Y 195 W, Gold 6448Y 225 W); the guide's Table 3 was not
    # re-read, so this is not claimed to be its full list.
    "xr7620": [125, 165, 195, 225],
}
# Modeled PSU classes. On the real XR8000r the AC options are 1400 W
# (Platinum, 100–240 V; derated to 1050 W at 100–120 V) and 1800 W
# (Titanium, 200–240 V only); 800/1100/1400 W are −48 V DC units. 800 W
# and 1100 W AC supplies exist elsewhere in the XR line (XR5610/XR7620).
PSU_CAPACITIES = [800, 1100, 1400]
# XR8000 sleds have 8 DDR5 slots; XR4000 sleds have 4 DDR4 slots
# (Dell PowerEdge XR-Series spec sheet, Jan 2026).
DIMM_COUNTS = [2, 4, 8]


# DCI-098: which fan law the engine runs (twinkit/fancontrol.py).
FanController = Literal["integral", "pi", "pi-fixed"]
# DCI-298: how the fan wall turns speed into air. "linear" scales airflow by
# the fans still turning; "network" solves fan curves against the chassis
# (twinkit/fannetwork.py), with air running back through a dead fan.
AirflowModel = Literal["linear", "network"]
# What a fan that has just died leaves in its opening, on the network model.
FanBackflow = Literal["stopped", "flap"]
# DCI-298 §5: how the controller spends fan speed on the network model.
# "common" runs every fan at one speed (the law every earlier trace used);
# "zone-first" gives each duct's fans their own integral loop on the part
# that duct cools, so a dead fan's neighbours speed up first.
FanZoning = Literal["common", "zone-first"]
# DCI-320: the air's density. "constant" is the 1.2 kg/m³ less 9 % per
# 1,000 m every earlier trace used; "ideal-gas" is twinkit.air.density at the
# site's standard pressure and the inlet's own temperature.
AirModel = Literal["constant", "ideal-gas"]


# DCI-275: the supply's efficiency at full load. "earlier" is the 94 % every
# earlier trace used, which has no source; "certified" is the 91 % minimum of
# an 80 PLUS Titanium supply (230 V internal redundant). The other points are
# the same.
PsuCurve = Literal["earlier", "certified"]


class ServerConfig(CamelModel):
    platform: Platform = "xr8000"
    cpu_tdp_w: int = 205          # must be in PLATFORM_TDP_TIERS (a rule)
    thermal_config: ThermalConfig = "standard"
    dimms: int = 8                # one of DIMM_COUNTS
    drive_type: DriveType = "ssd"
    drives: int = Field(2, ge=0, le=8)
    accels_single_wide: int = Field(0, ge=0, le=2)
    io_card_w: int = Field(25, ge=0, le=100)
    psu_count: int = Field(2, ge=1, le=2)
    psu_capacity_w: int = 1400    # one of PSU_CAPACITIES
    redundancy: Redundancy = "1+1"
    # --- PowerEdge XR7620 only; the other platforms ignore these ----------
    access: Access = "front"
    # Double-width, full-length cards. The guide allows two; the field
    # admits more so that the rule can say why a third is refused.
    accels_double_wide: int = Field(0, ge=0, le=4)
    gpu_model: GpuModel = "a30"
    optics: Optics = "sfp"
    storage_media: StorageMedia = "e3s"
    # Fan loop (DCI-098). "integral" is the law every earlier trace used
    # (rpm += kp × error, an integral controller); "pi" is a PI whose gain
    # is scheduled on the engine's own plant; "pi-fixed" one fixed gain.
    # Left out of serialization while default, so earlier bodies and
    # digests are byte-identical.
    fan_controller: FanController = "integral"
    # The feed (TI-042). "ac" is the line every earlier trace used; "dc48" is
    # a -48 V battery behind a cable, and the three fields below apply to it
    # alone. All four are left out of serialization on "ac".
    feed: Feed = "ac"
    cable_ohm: float = Field(0.2, ge=0, le=1.0)  # loop resistance, both legs
    battery_ah: float = Field(100, ge=1, le=1000)
    battery_start_pct: float = Field(100, ge=1, le=100)  # charge at t=0
    # The fan wall (DCI-298). "linear" is the rule every earlier trace used.
    # On "network" a dead fan is a "stopped" rotor unless the fans carry a
    # back-flow "flap". Both are left out of serialization on "linear".
    airflow_model: AirflowModel = "linear"
    fan_backflow: FanBackflow = "stopped"
    # Left out of serialization on "common", so every earlier body and
    # digest is byte-identical. Only the network model reads it.
    fan_zoning: FanZoning = "common"
    # The supply's full-load point (DCI-275); left out of serialization on
    # "earlier", so every earlier body and digest is byte-identical.
    psu_curve: PsuCurve = "earlier"

    @model_serializer(mode="wrap")
    def _omit_defaults(self, handler):
        data = handler(self)
        if self.airflow_model == "linear":
            for key in ("airflow_model", "airflowModel", "fan_backflow", "fanBackflow"):
                data.pop(key, None)
        if self.fan_zoning == "common":
            data.pop("fan_zoning", None)
            data.pop("fanZoning", None)
        if self.fan_controller == "integral":
            data.pop("fan_controller", None)
            data.pop("fanController", None)
        if self.psu_curve == "earlier":
            data.pop("psu_curve", None)
            data.pop("psuCurve", None)
        if self.feed == "ac":
            for key in ("feed", "cable_ohm", "cableOhm", "battery_ah",
                        "batteryAh", "battery_start_pct", "batteryStartPct"):
                data.pop(key, None)
        return data


class Workload(CamelModel):
    """Utilization dials, each 0–100."""

    cpu_pct: int = Field(0, ge=0, le=100)
    mem_pct: int = Field(0, ge=0, le=100)
    storage_pct: int = Field(0, ge=0, le=100)
    accel_pct: int = Field(0, ge=0, le=100)


Dust = Literal["clean", "moderate", "heavy"]
Vibration = Literal["none", "roadside", "vehicle"]


class Environment(CamelModel):
    """The unlocked sliders — the whole point of this twin."""

    inlet_c: float = Field(25, ge=-25, le=65)
    altitude_m: int = Field(0, ge=0, le=3000)
    dust: Dust = "moderate"
    filter_months: float = Field(0, ge=0, le=24)
    vibration: Vibration = "none"
    # Site air (DCI-288). ``rh_pct`` None is the model every earlier trace
    # used, with no humidity at all; a number turns the site-air model on.
    # The two coupon rates are what a silver and a copper coupon hung at the
    # site for 30 days measured, in Å; the defaults are inside ISA-71.04 G1.
    # All five are left out of serialization while ``rh_pct`` is None.
    rh_pct: float | None = Field(None, ge=1, le=100)
    silver_rate_a_month: float = Field(150, ge=0, le=10000)
    copper_rate_a_month: float = Field(250, ge=0, le=10000)
    chem_filter_eff: float = Field(0, ge=0, le=0.95)   # gas-phase filter
    powered_fraction: float = Field(1, ge=0, le=1)     # share of time switched on
    # Air density (DCI-320). Left out of serialization on "constant".
    air_model: AirModel = "constant"

    @model_serializer(mode="wrap")
    def _omit_site_air_when_off(self, handler):
        data = handler(self)
        if self.rh_pct is None:
            for key in ("rh_pct", "rhPct", "silver_rate_a_month", "silverRateAMonth",
                        "copper_rate_a_month", "copperRateAMonth",
                        "chem_filter_eff", "chemFilterEff",
                        "powered_fraction", "poweredFraction"):
                data.pop(key, None)
        if self.air_model == "constant":
            data.pop("air_model", None)
            data.pop("airModel", None)
        return data


EventAction = Literal[
    "set-workload",       # swap the workload dials mid-run
    "kill-fan",           # index 0–3
    "restore-fan",
    "kill-psu",
    "set-inlet",          # value = °C (the heat wave / cold snap)
    "set-filter-months",  # value = months of accumulated fouling
    "clean-filter",       # somebody finally changed it
    "voltage-sag",        # value = % of nominal voltage, seconds = duration
    "pull-fan",           # index: a dead fan is taken out, the slot left open
    "fit-blank",          # index: a blanking plate over a dead fan's opening
    "set-humidity",       # value = % relative humidity of the inlet air
]


class SimEvent(CamelModel):
    """A timed intervention — deterministic, so the engine stays pure and
    the trace reproducible."""

    at_s: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None
    seconds: float | None = None
    workload: Workload | None = None


class Scenario(CamelModel):
    config: ServerConfig = ServerConfig()
    workload: Workload = Workload()
    environment: Environment = Environment()
    duration_s: int = Field(600, ge=10, le=7200)
    events: list[SimEvent] = Field(default_factory=list)
    # True = the run opens on a sled that has already been carrying this
    # workload in this environment long enough to settle (fans at their
    # operating point, thermal masses warm). False = a cold start: masses
    # at ambient, fans at the floor.
    warm_start: bool = False


# --- Validation rules ------------------------------------------------------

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
    accel_power_w: float
    dimm_power_w: float
    drive_power_w: float
    io_power_w: float
    platform_power_w: float
    fan_power_w: float
    # Double-width cards (XR7620); 0 on the other platforms. Inside the sum.
    gpu_power_w: float = 0.0
    dc_power_w: float
    # Wall side — including the feed the R760 never has to think about.
    ac_power_w: float
    psu_efficiency: float
    psu_load_pct: float
    alive_psus: int
    input_v_pct: float        # % of nominal feed voltage (100 = healthy)
    input_current_a: float    # what the sagging feed forces the PSUs to draw
    # Airflow & thermals.
    fan_rpm_pct: float
    alive_fans: int
    airflow_cfm: float
    fouling_pct: float        # filter fouling, as % airflow resistance added
    # What the fans would draw for this tick's airflow through a clean
    # filter (W), so fan_power_w - fan_power_clean_w is what the dust adds.
    # Not a term of the power balance: it is a what-if, and nothing sums it.
    fan_power_clean_w: float = 0.0
    # True when the fans are at their cap. The airflow is then short, not
    # held, and the dust costs temperature instead of watts.
    fan_ceiling: bool = False
    inlet_effective_c: float
    cpu_temp_c: float
    accel_temp_c: float
    gpu_temp_c: float = 0.0   # a double-width card; with none fitted, the air behind the processors
    drive_temp_c: float
    exhaust_c: float
    delta_t_c: float
    # Protective state.
    cpu_throttling: bool
    accel_throttling: bool
    perf_lost_pct: float           # CPU clock clipped by its throttle clamp
    accel_perf_lost_pct: float     # accelerator clipped by its throttle clamp
    gpu_throttling: bool = False
    gpu_perf_lost_pct: float = 0.0  # double-width cards clipped by their clamp
    storage_perf_lost_pct: float   # vibration tax on spinning drives
    # Region id → temperature, for the chassis coloring. Keys must exist
    # in the anatomy (asserted in tests).
    region_temps: dict[str, float]
    # -48 V battery feed only (TI-042); None, and absent on the wire, on AC.
    # On a battery, ac_power_w is what the supply takes at its own input,
    # input_current_a the cable current and input_v_pct the supply's input
    # as % of 48 V.
    input_voltage_v: float | None = None    # at the supply's terminals
    battery_voltage_v: float | None = None  # at the battery, ahead of the cable
    battery_pct: float | None = None        # charge left as the tick began
    cable_loss_w: float | None = None       # I^2 R
    # Network airflow model only (DCI-298); None, and absent on the wire, on
    # the linear model. Air through each duct behind the fan wall (zone id →
    # CFM), air returned to the front through dead fans, and how far the
    # most-starved duct is below its airflow with every fan healthy at this
    # speed and this filter.
    zone_cfm: dict[str, float] | None = None
    backflow_cfm: float | None = None
    near_zone_shortfall_pct: float | None = None
    # Zone-first fan control only (DCI-298 §5); None, and absent on the wire,
    # otherwise. Each duct's fan speed (zone id → % rpm) and the temperature
    # of the part that duct's loop watches (the processor in the sled's lane
    # A, the cards in lane B, each socket on the XR7620).
    zone_rpm_pct: dict[str, float] | None = None
    zone_temp_c: dict[str, float] | None = None
    # Site-air model only (DCI-288); None, and absent on the wire, without a
    # humidity. The inlet air's humidity once it is at mid-box temperature,
    # its dew point, and whether a part is still colder than that dew point.
    board_rh_pct: float | None = None
    dew_point_c: float | None = None
    condensing: bool | None = None

    @model_serializer(mode="wrap")
    def _omit_battery_fields_on_ac(self, handler):
        data = handler(self)
        if self.battery_voltage_v is None:
            for key in ("input_voltage_v", "inputVoltageV", "battery_voltage_v",
                        "batteryVoltageV", "battery_pct", "batteryPct",
                        "cable_loss_w", "cableLossW"):
                data.pop(key, None)
        if self.zone_cfm is None:
            for key in ("zone_cfm", "zoneCfm", "backflow_cfm", "backflowCfm",
                        "near_zone_shortfall_pct", "nearZoneShortfallPct"):
                data.pop(key, None)
        if self.zone_rpm_pct is None:
            for key in ("zone_rpm_pct", "zoneRpmPct", "zone_temp_c", "zoneTempC"):
                data.pop(key, None)
        if self.board_rh_pct is None:
            for key in ("board_rh_pct", "boardRhPct", "dew_point_c", "dewPointC",
                        "condensing"):
                data.pop(key, None)
        return data


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class MetalLife(CamelModel):
    """One coupon metal's answer at this site (DCI-288). Years are
    illustrative: they hang on one calibration point that is a modelling
    choice. The ratios are the result."""

    metal: str                     # "copper" or "silver"
    coupon_rate_a_month: float     # what the coupon measured, Å per 30 days
    severity: str                  # this coupon's ISA-71.04 class
    on_ratio: float                # board rate over coupon rate while powered
    board_rate_a_month: float      # after the filter and the duty cycle
    off_over_on: float | None      # how many times faster switched off; None if the powered rate is 0
    median_years: float | None     # None when the rate is zero
    loss_five_years_pct: float
    years_to_one_pct: float | None


class SiteAir(CamelModel):
    """The site-air read-out of a run (DCI-288)."""

    isa_class: str                 # the worse coupon's class
    inlet_rh_pct: float            # at t=0
    board_rh_pct: float            # mean over the powered ticks
    dew_point_c: float | None      # of the opening air
    condensing_seconds: int
    wet_dust_off: bool             # inlet humidity at or above the 60 % line
    wet_dust_on: bool              # board humidity at or above it while powered
    powered_fraction: float
    chem_filter_eff: float
    metals: list[MetalLife]
    binding_metal: str             # the metal with the shorter median life
    loss_five_years_pct: float     # either mechanism, taken as independent
    # d ln(median life of the binding metal) / d ln(constant), for each
    # estimated constant of its rate law.
    life_sensitivity: dict[str, float]
    # d ln(five-year loss) / d ln(sigma), the lognormal scatter.
    loss_sigma_sensitivity: float
    note: str


class Summary(CamelModel):
    peak_dc_w: float
    peak_ac_w: float
    steady_dc_w: float
    steady_cpu_temp_c: float
    throttle_seconds: int
    shutdown: bool
    shutdown_reason: str = ""
    # XR7620 only: the inlet ceiling Dell's restriction tables give this
    # build at the scenario's altitude, the part that sets it and the table.
    # None on the other platforms, and when a part is refused or not listed.
    ceiling_c: float | None = None
    ceiling_part: str = ""
    ceiling_table: str = ""
    ceiling_note: str = ""
    # -48 V battery feed only (TI-042), worked from the load of the last tick
    # that ran; absent on AC. The battery voltage at which this load pulls the
    # supply's input down to its minimum, the two thresholds, and the charge
    # between that voltage and the disconnect's.
    battery_dropout_v: float | None = None
    disconnect_v: float | None = None
    supply_min_v: float | None = None
    stranded_pct: float | None = None
    # Site-air model only (DCI-288); absent without a humidity.
    site_air: SiteAir | None = None

    @model_serializer(mode="wrap")
    def _omit_battery_fields_on_ac(self, handler):
        data = handler(self)
        if self.site_air is None:
            data.pop("site_air", None)
            data.pop("siteAir", None)
        if self.battery_dropout_v is None:
            for key in ("battery_dropout_v", "batteryDropoutV", "disconnect_v",
                        "disconnectV", "supply_min_v", "supplyMinV",
                        "stranded_pct", "strandedPct"):
                data.pop(key, None)
        return data


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Chassis map -----------------------------------------------------------

RegionKind = Literal[
    "filter", "storage", "cooling", "memory", "cpu", "accel", "io",
    "power", "management",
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
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ---------------------------------------------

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
