"""Data models for the PowerEdge MX7000 shared-infrastructure simulator.

Same conventions as every twin: snake_case in Python, camelCase over the
wire; ``POST /api/simulate`` takes a ``Scenario`` and returns the
deterministic trace (the R760Thermal pattern). The subject differs: this
is a 7U modular chassis where fans and PSUs belong to the *chassis*, not
to any sled — so the physics of interest is what sharing does. One hot
sled raises the fan bill for all eight bays, PSU redundancy is a pooled
policy rather than a per-server pair, and a storage sled's activity
follows whichever compute sled owns it.

Scope framing (physics_specs file 10 §1): correct relationships and
orders of magnitude, not CFD. Every constant lives in ``constants.py``
with a source field; estimates are flagged through to the UI.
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

SledKind = Literal["compute", "storage", "empty"]
Redundancy = Literal["grid", "n+1", "none"]

SLED_COUNT = 8
FAN_COUNT = 9   # 4 front + 5 rear hot-swap fans, chassis-level
PSU_MAX = 6

CPU_TDP_TIERS = [125, 165, 205, 250, 270, 350]
DIMM_COUNTS = [8, 16, 24, 32]


class SledConfig(CamelModel):
    """One of the eight single-width bays. A storage sled has no CPUs of
    its own — its drive activity follows the compute sled named by
    ``owner_slot`` (1-based), which is the chassis's composability story."""

    kind: SledKind = "empty"
    cpu_tdp_w: int = 205            # compute sleds: one of CPU_TDP_TIERS
    dimms: int = Field(16, ge=0, le=32)
    drives: int = Field(2, ge=0, le=6)   # compute sleds' local drives
    owner_slot: int | None = None   # storage sleds: owning compute slot (1–8)
    # Read only when kind is "empty": is a sled blank fitted? False leaves the
    # bay a hole the shared fans draw through (engine.slot_shares). Left out
    # of serialization while true, so earlier bodies are byte-identical.
    blank: bool = True

    @model_serializer(mode="wrap")
    def _omit_fitted_blank(self, handler):
        data = handler(self)
        if self.blank:
            data.pop("blank", None)
        return data


# DCI-098: which fan law the engine runs (twinkit/fancontrol.py).
FanController = Literal["integral", "pi", "pi-fixed"]


class ChassisConfig(CamelModel):
    # The chassis has eight bays. A ninth sled is a validation error (a 422
    # at the HTTP edge), not something the engine is asked to place.
    sleds: list[SledConfig] = Field(
        default_factory=lambda: [SledConfig() for _ in range(SLED_COUNT)],
        max_length=SLED_COUNT,
    )
    psu_count: int = Field(6, ge=2, le=PSU_MAX)
    redundancy: Redundancy = "grid"
    power_cap_w: int = Field(0, ge=0)   # 0 = uncapped chassis power budget
    # Fan loop (DCI-098). "integral" is the law every earlier trace used
    # (rpm += kp × error, an integral controller); "pi" is a PI whose gain
    # is scheduled on the engine's own plant; "pi-fixed" one fixed gain.
    # Left out of serialization while default, so earlier bodies and
    # digests are byte-identical.
    fan_controller: FanController = "integral"

    @model_serializer(mode="wrap")
    def _omit_default_fan_controller(self, handler):
        data = handler(self)
        if self.fan_controller == "integral":
            data.pop("fan_controller", None)
            data.pop("fanController", None)
        return data


class SledLoad(CamelModel):
    """Utilization dials for one sled, each 0–100."""

    cpu_pct: int = Field(0, ge=0, le=100)
    mem_pct: int = Field(0, ge=0, le=100)
    storage_pct: int = Field(0, ge=0, le=100)


class Workload(CamelModel):
    loads: list[SledLoad] = Field(default_factory=lambda: [SledLoad() for _ in range(SLED_COUNT)])


# DCI-320: the air's density. "constant" is the 1.2 kg/m³ every earlier trace
# used; "ideal-gas" is twinkit.air.density at sea level and the inlet's own
# temperature (this twin has no altitude).
AirModel = Literal["constant", "ideal-gas"]


class Environment(CamelModel):
    inlet_c: float = Field(22, ge=15, le=45)
    # Left out of serialization on "constant", so every earlier body and
    # digest is byte-identical.
    air_model: AirModel = "constant"

    @model_serializer(mode="wrap")
    def _omit_default_air_model(self, handler):
        data = handler(self)
        if self.air_model == "constant":
            data.pop("air_model", None)
            data.pop("airModel", None)
        return data


EventAction = Literal[
    "set-sled-load",     # index = slot 0–7, load = new dials
    "set-all-load",      # load applied to every occupied sled
    "kill-fan",          # index 0–8
    "restore-fan",
    "kill-psu",          # one PSU fails (lowest-numbered alive)
    "lose-feed",         # index 0 = feed A, 1 = feed B
    "restore-feed",
    "set-inlet",         # value = °C
    "reassign-storage",  # index = storage slot 0–7, value = new owner slot 1–8
    # index = slot 0–7; value 1 leaves a blank in the bay, anything else
    # leaves it open. On an already empty bay it only fits or removes the blank.
    "pull-sled",
    "insert-sled",       # index = slot 0–7: the sled pulled from it goes back
]


class SimEvent(CamelModel):
    """A timed intervention — interactive dials made deterministic so the
    engine stays pure and every run is reproducible."""

    at_s: int = Field(ge=0)
    action: EventAction
    index: int | None = None
    value: float | None = None
    load: SledLoad | None = None


class Scenario(CamelModel):
    config: ChassisConfig = ChassisConfig()
    workload: Workload = Workload()
    environment: Environment = Environment()
    duration_s: int = Field(600, ge=10, le=7200)
    events: list[SimEvent] = Field(default_factory=list)


# --- Validation rules ------------------------------------------------------

RuleLevel = Literal["ok", "warning", "error"]


class Validation(CamelModel):
    rule_id: str
    level: RuleLevel
    message: str
    source: str


# --- Simulation output -----------------------------------------------------

class SimState(CamelModel):
    """One sim tick; pure data the renderer consumes. Per-sled lists are
    indexed by slot (0–7); empty bays read 0 W / inlet temperature."""

    t: int
    powered_on: bool
    sled_power_w: list[float]
    sled_temp_c: list[float]
    sled_throttling: list[bool]
    hottest_slot: int            # 1-based; 0 when nothing is powered
    fabric_power_w: float
    mgmt_power_w: float
    fan_power_w: float
    dc_power_w: float
    ac_power_w: float
    psu_efficiency: float
    psu_load_pct: float
    alive_psus: int
    feed_a_up: bool
    feed_b_up: bool
    fan_rpm_pct: float
    alive_fans: int
    airflow_cfm: float
    inlet_c: float
    exhaust_c: float
    delta_t_c: float
    chassis_capped: bool
    region_temps: dict[str, float]
    # The fan bill (fanbill.py, MODEL.md). An allocation of fan_power_w, not
    # a measurement: need is the rpm that would hold that sled alone at
    # target (0 for an empty bay); the two bills each sum to fan_power_w.
    sled_fan_need_pct: list[float] = Field(default_factory=lambda: [0.0] * SLED_COUNT)
    sled_fan_bill_w: list[float] = Field(default_factory=lambda: [0.0] * SLED_COUNT)
    sled_fan_bill_by_power_w: list[float] = Field(default_factory=lambda: [0.0] * SLED_COUNT)
    # Share of the fan wall's air leaving through open bays (no blank), in %.
    # Emitted only when non-zero.
    bypass_pct: float = 0.0

    @model_serializer(mode="wrap")
    def _omit_zero_bypass(self, handler):
        data = handler(self)
        if not self.bypass_pct:
            data.pop("bypass_pct", None)
            data.pop("bypassPct", None)
        return data


class LogEntry(CamelModel):
    t: int
    severity: Literal["info", "warning", "critical"]
    message: str


class Summary(CamelModel):
    peak_dc_w: float
    peak_ac_w: float
    steady_dc_w: float
    steady_fan_w: float
    hottest_sled_c: float
    throttle_seconds: int
    shutdown: bool
    shutdown_reason: str = ""
    # Each sled's fan energy over the run, by the Shapley bill and by the
    # split-by-power bill. Each list sums to the run's fan energy.
    fan_bill_wh: list[float] = Field(default_factory=lambda: [0.0] * SLED_COUNT)
    fan_bill_by_power_wh: list[float] = Field(default_factory=lambda: [0.0] * SLED_COUNT)


class SimResponse(CamelModel):
    validations: list[Validation]
    trace: list[SimState]
    log: list[LogEntry]
    summary: Summary


# --- Chassis map -----------------------------------------------------------

RegionKind = Literal["bay", "cooling", "power", "management", "fabric"]


class ChassisRegion(CamelModel):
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
    regions: list[ChassisRegion]
    overview: str
    sources: list[dict[str, str]] = Field(default_factory=list)


# --- Presets & teaching layer ----------------------------------------------

class ConfigPreset(CamelModel):
    id: str
    name: str
    blurb: str
    config: ChassisConfig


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
