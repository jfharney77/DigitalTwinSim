"""Data models for the client-device physics simulator (physics_specs/07).

One app, two product personalities — the Alienware gaming machines
(laptop or desktop tower) and the Dell Pro Max Plus mobile workstation
with its optional discrete NPU. Same conventions as every twin:
snake_case in Python, camelCase over the wire; ``POST /api/simulate``
takes a ``Scenario`` and returns the deterministic timestepped trace;
the frontend owns only the playback clock.

Scope framing (spec 07 + the R760 thermal spec it extends): a simplified,
legible physics model — correct relationships and orders of magnitude,
not a benchmark. Every constant lives in ``constants.py`` with a source
field, and estimates are flagged through to the UI.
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


# --- Configuration --------------------------------------------------------

Product = Literal["alienware", "promax", "pro"]     # "pro": Dell Pro (DCI-162)
# "aio": an all-in-one (DCI-162): no battery, an internal supply, and the
# panel is a load on that supply.
FormFactor = Literal["laptop", "desktop", "aio"]
# The 80 PLUS class of an internal supply; None keeps the tower's curve.
PsuClass = Literal["bronze", "gold", "platinum"]
PerfMode = Literal["quiet", "balanced", "performance"]
InferenceEngine = Literal["cpu", "gpu", "npu"]

# Tier tables (spec 07; all `estimate` — see constants.py for sources).
LAPTOP_CPU_PL1 = [45, 55, 65]
DESKTOP_CPU_PL1 = [65, 125, 150]
LAPTOP_GPU_TGP = [0, 80, 115, 140, 175]
DESKTOP_GPU_TGP = [0, 200, 300, 450]
BATTERY_WH = [68, 90, 96, 97]      # 96 Wh = Dell Pro Max 16 Plus (StorageReview spec table)
CHARGER_W = [130, 165, 180, 240, 280, 330]  # 165/280 W = Pro Max 16 Plus adapters
DESKTOP_PSU_W = [750, 1000, 1500]


# What the outer shell is made of where a person touches it (DCI-105).
# "not-stated" is the default and means exactly that: no contact temperature
# is computed and the skin cap acts on the surface temperature, as it always
# has. No product preset names a material Dell has not stated for it.
ShellMaterial = Literal["not-stated", "aluminium", "magnesium-alloy", "glass", "abs"]
# What the skin cap is compared with: the surface temperature (the default),
# or what the hand feels on the surface it is touching.
SkinCapMode = Literal["surface", "contact"]


class Shell(CamelModel):
    palm_rest: ShellMaterial = "not-stated"   # the tower reads this as its side panel
    underside: ShellMaterial = "not-stated"


# How a machine is being used (DCI-317). None, the default, keeps the older
# on_lap boolean and every earlier trace. "desk" and "lap" are a clamshell's;
# the other four need a 360-degree hinge (DeviceConfig.convertible).
Posture = Literal["desk", "lap", "tent", "stand", "tablet-held", "tablet-flat"]


# DCI-098: which fan law the engine runs (twinkit/fancontrol.py).
FanController = Literal["integral", "pi", "pi-fixed"]


# DCI-305: the shared charge curves (twinkit.charge.MODES).
ChargeCurve = Literal["standard", "express", "boost"]
# DCI-282: where a power brick is lying. "free": all six faces in air;
# "desk": on its base; "cushion": sunk into a soft surface.
AdapterPlacement = Literal["free", "desk", "cushion"]
# The bricks app/adapter.py knows.
AdapterId = Literal["dell-gan-100w"]


class DeviceConfig(CamelModel):
    product: Product = "alienware"
    form_factor: FormFactor = "laptop"      # promax is laptop-only (validated)
    cpu_pl1_w: int = 55                     # sustained power limit tier
    gpu_tgp_w: int = 140                    # discrete GPU tier (0 = none)
    npu: bool = False                       # promax option: discrete AI-100 card
    ram_gb: int = Field(32, ge=8, le=256)
    nvme_count: int = Field(1, ge=1, le=4)
    battery_wh: int = 90                    # ignored for desktops
    battery_health_pct: int = Field(100, ge=50, le=100)
    charger_w: int = 240                    # laptop charger (desktop uses PSU)
    psu_capacity_w: int = 1000              # desktop tower PSU
    shell: Shell = Shell()
    skin_cap_mode: SkinCapMode = "surface"
    # Fan loop (DCI-098). "integral" is the law every earlier trace used
    # (rpm += kp × error, an integral controller); "pi" is a PI whose gain
    # is scheduled on the engine's own plant; "pi-fixed" one fixed gain.
    # Left out of serialization while default, so earlier bodies and
    # digests are byte-identical.
    fan_controller: FanController = "integral"
    # DCI-162 / DCI-212. All four are left out of serialization while unset,
    # so every earlier body and digest is byte-identical.
    panel_w: int = Field(0, ge=0, le=60)    # a built-in panel's draw (all-in-one)
    psu_class: PsuClass | None = None       # internal supply's 80 PLUS class
    cpu_pl2_w: int | None = Field(None, ge=10, le=400)  # None: PL1 x pl2_multiplier
    fan_count: int | None = Field(None, ge=1, le=8)     # None: the form factor's
    # Device-class rows (DCI-317, DCI-292, DCI-287). Each is left out of
    # serialization while unset, and while unset the engine runs exactly as
    # it did, so every earlier body, trace and digest is byte-identical.
    # Everything but CPU, GPU, NPU and fans (display, memory, storage,
    # board), W. None: the form factor's platform, RAM and NVMe constants.
    rest_w: float | None = Field(None, ge=1, le=80)
    # The sustained CPU+GPU+NPU heat this chassis sheds on a desk, W.
    # None: the 16-inch estimate (budget_laptop_base_w and the GPU tier).
    chassis_budget_w: float | None = Field(None, ge=5, le=400)
    # A 360-degree hinge: the tent, stand and tablet postures exist.
    convertible: bool = False
    # Footprint of the shell, mm². Sets the skin resistance against the
    # reference shell (skin_area_ref_mm2). None: the reference resistance.
    shell_area_mm2: float | None = Field(None, ge=20_000, le=200_000)
    # CUDA cores of the fitted GPU. Set, the trace carries the clock a
    # power cap allows and the render rate that follows from it.
    gpu_cores: int | None = Field(None, ge=256, le=32_768)
    # The device side of a USB-C charging contract, W: below sink_min_w the
    # laptop takes nothing from the charger, above sink_max_w it takes no
    # more. None: the charger's rating is what the laptop takes.
    sink_min_w: float | None = Field(None, ge=0, le=330)
    sink_max_w: float | None = Field(None, ge=1, le=330)
    # DCI-305: which shared charge curve the pack follows (twinkit/charge.py),
    # in pack-relative rates. None keeps the fixed charge_rate_max_w and the
    # linear taper every earlier trace used.
    charge_curve: ChargeCurve | None = None
    # DCI-282: a named power brick (app/adapter.py) and where it is lying.
    # Set, its load-dependent loss replaces the flat charger_efficiency and
    # the trace carries its loss, wall draw and surface temperature. None
    # keeps the flat figure. All three are left out of the wire while unset.
    adapter_id: AdapterId | None = None
    adapter_placement: AdapterPlacement | None = None

    @model_serializer(mode="wrap")
    def _omit_defaults(self, handler):
        data = handler(self)
        unset = [
            ("rest_w", "restW", self.rest_w is None),
            ("chassis_budget_w", "chassisBudgetW", self.chassis_budget_w is None),
            ("convertible", "convertible", not self.convertible),
            ("shell_area_mm2", "shellAreaMm2", self.shell_area_mm2 is None),
            ("gpu_cores", "gpuCores", self.gpu_cores is None),
            ("sink_min_w", "sinkMinW", self.sink_min_w is None),
            ("sink_max_w", "sinkMaxW", self.sink_max_w is None),
            ("charge_curve", "chargeCurve", self.charge_curve is None),
            ("adapter_id", "adapterId", self.adapter_id is None),
            ("adapter_placement", "adapterPlacement", self.adapter_placement is None),
            ("fan_controller", "fanController", self.fan_controller == "integral"),
            ("panel_w", "panelW", self.panel_w == 0),
            ("psu_class", "psuClass", self.psu_class is None),
            ("cpu_pl2_w", "cpuPl2W", self.cpu_pl2_w is None),
            ("fan_count", "fanCount", self.fan_count is None),
        ]
        for name, alias, is_default in unset:
            if is_default:
                data.pop(name, None)
                data.pop(alias, None)
        return data


class Workload(CamelModel):
    """Demand dials, each 0–100. NPU demand only does anything when the
    config carries the discrete NPU card."""

    cpu_pct: int = Field(0, ge=0, le=100)
    gpu_pct: int = Field(0, ge=0, le=100)
    npu_pct: int = Field(0, ge=0, le=100)
    # What the load *is*: a game/render (reads out as FPS) or a local LLM
    # (reads out as tokens). Dials alone cannot tell a ray-traced game
    # from GPU inference; NPU demand always means inference.
    inference: bool = False


class Environment(CamelModel):
    ambient_c: float = Field(22, ge=10, le=45)
    on_lap: bool = False                    # bottom-intake blockage
    perf_mode: PerfMode = "balanced"
    plugged_in: bool = True
    start_charge_pct: int = Field(100, ge=1, le=100)
    # Background level of the room, dB(A) (DCI-064). None takes the
    # constants file's room_dba (20, a quiet office at night).
    room_dba: float | None = Field(None, ge=0, le=70)
    # Dust on the vents and fins (TI-031), as the share of airflow it takes
    # away at any fan speed. An illustrative dial: nothing here says how long
    # a machine takes to reach a given figure. Left out of serialization at
    # 0, so earlier bodies and digests are byte-identical.
    dust_pct: float = Field(0, ge=0, le=60)
    # How the machine is being used (DCI-317). None keeps on_lap as the only
    # posture rule; set, it replaces on_lap. Left out of serialization while
    # None, so earlier bodies and digests are byte-identical.
    posture: Posture | None = None

    @model_serializer(mode="wrap")
    def _omit_clean(self, handler):
        data = handler(self)
        if not self.dust_pct:
            data.pop("dust_pct", None)
            data.pop("dustPct", None)
        if self.posture is None:
            data.pop("posture", None)
        return data


EventAction = Literal[
    "set-workload",
    "unplug",
    "plug-in",
    "set-ambient",
    "set-on-lap",       # value: 1/0
    "set-mode",         # mode field
    "set-charger",      # value: watts
    "clean-filter",     # vents and fins cleaned: dust goes to 0 (TI-031)
    "set-posture",      # posture field (DCI-317); set-on-lap stays as an alias
]


class SimEvent(CamelModel):
    at_s: int = Field(ge=0)
    action: EventAction
    value: float | None = None
    mode: PerfMode | None = None
    workload: Workload | None = None
    posture: Posture | None = None

    @model_serializer(mode="wrap")
    def _omit_posture(self, handler):
        data = handler(self)
        if self.posture is None:
            data.pop("posture", None)
        return data


class Scenario(CamelModel):
    config: DeviceConfig = DeviceConfig()
    workload: Workload = Workload()
    environment: Environment = Environment()
    duration_s: int = Field(900, ge=10, le=14400)
    events: list[SimEvent] = Field(default_factory=list)


# --- Validation rules -----------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output ----------------------------------------------------

# "adapter-limited" (DCI-212): plugged in, the pack at its reserve, and the
# silicon cut to what the adapter can carry.
PlState = Literal[
    "idle", "pl2-boost", "pl1", "skin-limited", "budget-limited", "adapter-limited",
]


class SimState(CamelModel):
    """One sim tick; pure data the renderer consumes."""

    t: int
    powered_on: bool
    # Component powers (W). Their sum is system_power_w — the balance
    # identity asserted every tick in the tests.
    cpu_power_w: float
    gpu_power_w: float
    npu_power_w: float
    base_power_w: float
    fan_power_w: float
    system_power_w: float
    # Supply side. The energy identity (Alienware-twin style):
    # ac_input_w + battery_discharge_w == system_power_w + charge_w (±tol).
    ac_input_w: float
    battery_discharge_w: float
    charge_w: float
    battery_pct: float
    runtime_min: float          # est. minutes left at current draw (∞→0 plugged)
    psu_efficiency: float       # desktop PSU / laptop charger conversion point
    # Limits & thermals.
    pl_state: PlState
    # Seconds left in the PL2 boost window as the tick starts (DCI-101):
    # pl2_tau_s on a load step, 0 from the tick the sustained limit binds.
    boost_left_s: float
    cpu_temp_c: float
    gpu_temp_c: float
    skin_temp_c: float
    # What the hand feels on the surface it is touching (DCI-105): the palm
    # rest on a desk, the underside on a lap. skin_contact_c is the first
    # seconds of a touch, set by the shell material's effusivity, and is None
    # when that material is not stated. skin_contact_long_c is where a long
    # contact drifts to, which is the surface temperature itself.
    skin_contact_c: float | None
    skin_contact_long_c: float
    on_lap: bool
    fan_rpm_pct: float
    noise_dba: float
    cpu_throttling: bool
    gpu_throttling: bool
    # Performance proxies.
    fps_proxy: float            # gaming output ∝ GPU power delivered
    tokens_per_s: float         # inference output of the active engine
    tokens_per_joule: float     # per engine watt
    system_tokens_per_joule: float  # per system watt — what the battery sees
    active_engine: InferenceEngine | None
    region_temps: dict[str, float]
    # A built-in panel's watts (DCI-162); part of system_power_w. None, and
    # absent from the wire, on a machine whose panel is not modeled apart.
    panel_power_w: float | None = None
    # Air moved, as a percentage of what the clean fans move at full speed
    # (TI-031): fan speed times (1 - dust). Present only in a run that starts
    # with dust, where it parts company with fan_rpm_pct.
    airflow_pct: float | None = None
    # Posture runs only (DCI-317): the posture, the silicon budget it leaves,
    # the material under the person's skin (None when nothing is touched for
    # long, or the material is not stated) and which limit holds the CPU.
    posture: str | None = None
    posture_budget_w: float | None = None
    touched_material: str | None = None
    governing_limit: str | None = None
    # A GPU with a stated core count only (DCI-292): the clock its watts
    # allow, as a percentage of the clock ceiling, and the render rate, where
    # 100 is gpu_ref_cores at the ceiling.
    gpu_clock_pct: float | None = None
    render_rate_pct: float | None = None
    # A device with a charging window only (DCI-287): what it takes from the
    # charger that is plugged in, W. 0 when the charger is under the floor.
    adapter_available_w: float | None = None
    # A pack on a shared charge curve only (DCI-305): "cc" below the knee,
    # "cv" in the taper, "done" at 100 %, "idle" when nothing is charging it.
    charge_stage: str | None = None
    # A named power brick only (DCI-282): what it loses as heat, what it
    # draws at the wall, and its modeled surface temperature.
    adapter_loss_w: float | None = None
    adapter_wall_w: float | None = None
    adapter_surface_c: float | None = None

    @model_serializer(mode="wrap")
    def _omit_absent(self, handler):
        data = handler(self)
        if self.panel_power_w is None:
            data.pop("panel_power_w", None)
            data.pop("panelPowerW", None)
        if self.airflow_pct is None:
            data.pop("airflow_pct", None)
            data.pop("airflowPct", None)
        if self.posture is None:
            for k in ("posture", "posture_budget_w", "postureBudgetW",
                      "touched_material", "touchedMaterial",
                      "governing_limit", "governingLimit"):
                data.pop(k, None)
        if self.gpu_clock_pct is None:
            for k in ("gpu_clock_pct", "gpuClockPct", "render_rate_pct", "renderRatePct"):
                data.pop(k, None)
        if self.adapter_available_w is None:
            data.pop("adapter_available_w", None)
            data.pop("adapterAvailableW", None)
        if self.charge_stage is None:
            data.pop("charge_stage", None)
            data.pop("chargeStage", None)
        if self.adapter_loss_w is None:
            for k in ("adapter_loss_w", "adapterLossW", "adapter_wall_w", "adapterWallW",
                      "adapter_surface_c", "adapterSurfaceC"):
                data.pop(k, None)
        return data


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_system_w: float
    steady_system_w: float
    fps_minute_1: float
    fps_minute_15: float
    min_battery_pct: float
    throttle_seconds: int
    shutdown: bool
    shutdown_reason: str = ""
    # What the dust cost (TI-031), against the same scenario run with clean
    # vents, averaged over the last minute before cleaning (or of the run):
    # how much louder the meter reads, and how many fewer watts reach CPU,
    # GPU and NPU. None, and absent from the wire, in a run with no dust.
    extra_noise_db: float | None = None
    sustained_lost_w: float | None = None

    @model_serializer(mode="wrap")
    def _omit_clean(self, handler):
        data = handler(self)
        for name, alias in (("extra_noise_db", "extraNoiseDb"),
                            ("sustained_lost_w", "sustainedLostW")):
            if getattr(self, name) is None:
                data.pop(name, None)
                data.pop(alias, None)
        return data


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary
    # The length of the PL2 window (constants.pl2_tau_s, an estimate), echoed
    # so the map's boost bar never hard-codes it (DCI-101).
    boost_window_s: float
    # The room's background level this run was computed with, dB(A)
    # (DCI-064), so the noise readout can say how loud the fan is beside it.
    room_dba: float


# --- Device maps ----------------------------------------------------------

RegionKind = Literal[
    "cpu", "gpu", "npu", "memory", "storage", "battery", "cooling",
    "power", "board", "skin", "display",
]


class DeviceRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str


class DeviceMap(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DeviceRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Client-brand map (physics_specs/10 §8 — explainer, not a sim) --------

class Brand(CamelModel):
    id: str
    name: str
    formerly: str
    audience: str
    tiers: list[str]
    description: str


class BrandMap(CamelModel):
    overview: str
    naming_note: str
    since_note: str
    brands: list[Brand]
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ---------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    # V8: the canonical foil to run beside this preset (A/B compare).
    compare_preset_id: str | None = None
    config: DeviceConfig


class WorkloadPreset(CamelModel):
    id: str
    name: str
    workload: Workload


class Term(CamelModel):
    term: str
    meaning: str


class PageIntro(CamelModel):
    """The simulator page's opening paragraph and the instrument-label
    glossary — served so the reading level reaches the page chrome."""
    heading: str
    text: str
    terms: list[Term]


class GuidedScenario(CamelModel):
    id: str
    title: str
    narration: list[str]
    question: str
    scenario: Scenario
    # The config preset to run beside this scenario (A/B), if it has a foil.
    compare_preset_id: str | None = None


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    inputs: list[str]
    explanation: str


# --- Battery aging (DCI-063) ------------------------------------------------
# What a pack's "battery health" is the result of. POST /api/age takes an
# AgingProfile and returns an AgingResult; the build panel uses the result
# only to set battery_health_pct. The simulator never reads any of this.

ChargeMode = Literal["standard", "express", "primarily-ac", "adaptive", "custom"]


class AgingSegment(CamelModel):
    """One piece of a representative day. ``hold``: plugged in, sitting at
    whatever level the charge mode holds. ``cycle``: unplugged use,
    ``cycles`` discharges of depth ``dod`` lasting ``hours``."""

    kind: Literal["hold", "cycle"]
    hours: float = Field(0, ge=0, le=24)
    temp_c: float = Field(30, ge=0, le=60)
    cycles: float = Field(0, ge=0, le=5)
    dod: float = Field(0, ge=0, le=1)


class AgingProfile(CamelModel):
    charge_mode: ChargeMode = "standard"
    days: int = Field(3 * 365, ge=1, le=10 * 365)
    segments: list[AgingSegment] = Field(min_length=1, max_length=12)
    # Primarily AC Use holds between 50 and 80 % (Dell KB 000123069).
    ac_hold_pct: float = Field(80, ge=50, le=80)
    custom_start_pct: float | None = Field(None, ge=50, le=95)
    custom_stop_pct: float | None = Field(None, ge=55, le=100)


class AgingApplied(CamelModel):
    """A segment after the charge mode: the charge level it sits at."""

    hours: float
    soc_pct: float
    temp_c: float
    cycles: float
    dod: float
    mean_soc_pct: float


class AgingResult(CamelModel):
    health_pct: float
    calendar_loss_pct: float
    cycle_loss_pct: float
    # Health at the end of each month of the run.
    monthly: list[float]
    years_to_80: float | None
    # What the build panel puts on the slider: rounded, bounded 50 to 100.
    battery_health_pct: int
    applied: list[AgingApplied]
    model_label: str
    model_source: str
    estimated: bool
    notes: list[str]


class AgingPreset(CamelModel):
    id: str
    name: str
    summary: str
    profile: AgingProfile
    # The same profile's result at its own days, so the panel can show it
    # before any request.
    result: AgingResult


class AgingInfo(CamelModel):
    presets: list[AgingPreset]
    charge_modes: list[str]
    model_label: str
    model_source: str
    ocv_table: list[list[float]]
    notes: list[str]
