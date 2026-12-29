"""Data models for the Alienware m18 digital twin.

Same conventions as the GPU and R760 apps: snake_case in Python, camelCase
over the wire, so the React frontend can consume responses directly. Many
fields here end in a bare ``_w`` (watts) or embed digits (``_80_``), which
is exactly the ambiguous-camelization territory CLAUDE.md warns about — so
every such field pins its wire name with an explicit ``Field(alias=...)``
matching the normative API contract, rather than trusting ``to_camel``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "board",     # motherboard, EC, CPU/GPU dies
    "power",     # DC-in jack, charger/power-path stage
    "battery",   # the battery pack
    "cooling",   # fans, heat-pipe/vapor-chamber assembly
    "memory",    # SO-DIMMs, GPU VRAM
    "storage",   # M.2 SSDs
    "io",        # port clusters on the chassis edges
    "display",   # display-related parts (unused on this floorplan, reserved)
    "wireless",  # WLAN card
]

# Contract phase machine: monotonic, never regresses.
PowerPhase = Literal[
    "off", "detect", "handshake", "budget", "charge", "boot", "load", "steady",
    # Additive: phases only the charging-diagnostics trace reaches
    # (app/diagnostics.py). The plug-in trace never emits them.
    "cap", "taper", "heat", "resume", "swap",
]

ChargeStage = Literal["idle", "precharge", "cc", "cv", "full"]
Connector = Literal["barrel", "usbc"]
ThermalMode = Literal["quiet", "balanced", "performance", "fullSpeed"]
WorkloadKind = Literal["idle", "gaming", "fullLoad"]
Regime = Literal["adapter-limited", "within-budget", "throttled"]


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------


class AdapterOption(CamelModel):
    """One AC adapter the laptop can be plugged into.

    ``recognized=False`` models a failed PSID handshake — the 1-Wire ID chip
    in the adapter can't be read (damaged center pin, third-party brick), so
    the EC sees "Unknown" and distrusts the supply.
    """

    id: str
    name: str
    watts: float
    connector: Connector
    voltage: float
    amps: float
    recognized: bool = True
    description: str


class Battery(CamelModel):
    wh: float
    cells: int
    voltage: float
    express_charge: bool = True


class LaptopProfile(CamelModel):
    id: str
    name: str
    family: str
    cpu: str
    cpu_max_w: float = Field(alias="cpuMaxW")
    gpu: str
    gpu_tgp_w: float = Field(alias="gpuTgpW")
    battery: Battery
    adapters: list[AdapterOption]
    default_adapter_id: str
    idle_w: float = Field(alias="idleW")
    anatomy_id: str  # ties profile → anatomy floorplan
    description: str


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------


# DCI-305: how fast the bulk of the charge runs. "fixed" is the 90 W
# (ExpressCharge) or 60 W (standard) every earlier trace used, whatever the
# pack; "shared" is twinkit.charge's rule, a share of the pack's own capacity.
ChargeRule = Literal["fixed", "shared"]


class Scenario(CamelModel):
    profile_id: str
    adapter_id: str
    start_battery_pct: float = Field(ge=0, le=100)
    thermal_mode: ThermalMode
    workload: WorkloadKind
    # Left out of serialization on "fixed", so every earlier body and digest
    # is byte-identical.
    charge_rule: ChargeRule = "fixed"

    @model_serializer(mode="wrap")
    def _omit_default_charge_rule(self, handler):
        data = handler(self)
        if self.charge_rule == "fixed":
            data.pop("charge_rule", None)
            data.pop("chargeRule", None)
        return data


class SimulateRequest(CamelModel):
    scenario: Scenario


class PowerState(CamelModel):
    """One trace entry; pure data the renderer consumes.

    Energy invariant, every state: acW + batteryW == systemW + chargeW.
    """

    cycle: int  # == index in trace
    phase: PowerPhase
    stage_id: str  # stable kebab-case id from the research S0..S10 machine
    label: str
    description: str
    # Region ids lit up at this step; must exist in the profile's anatomy.
    active_regions: list[str]
    ac_w: float = Field(alias="acW")  # power drawn from the adapter
    system_w: float = Field(alias="systemW")  # CPU + GPU + rest of platform
    charge_w: float = Field(alias="chargeW")  # >0 charging into the battery
    battery_w: float = Field(alias="batteryW")  # >0 battery DIScharging
    battery_pct: float = Field(ge=0, le=100)
    charge_stage: ChargeStage
    cpu_w: float = Field(alias="cpuW")
    gpu_w: float = Field(alias="gpuW")
    fan_pct: float = Field(ge=0, le=100)
    hybrid: bool = False  # true while the battery supplements the adapter
    stalled: bool = False  # long stages the UI should dwell on
    cycle_cost: int = 1  # dwell weight, >=1
    # The hybrid-power clock (engine.hybrid_clock): how fast batteryW empties
    # this pack and how long until the floor. Null when not hybrid.
    drain_pct_per_hour: float | None = Field(default=None, alias="drainPctPerHour")
    minutes_to_floor: float | None = Field(default=None, alias="minutesToFloor")
    # The battery clock (engine.simulate(clock=True)): the seconds this step
    # stands for and the seconds since the first. Null when the clock is off.
    dt_s: float | None = Field(default=None, alias="dtS")
    elapsed_s: float | None = Field(default=None, alias="elapsedS")
    # What the EC has granted on this step: 0 before the handshake is over,
    # then the adapter's rating, or only the capped draw for an adapter it
    # cannot identify. The charge ceiling is the rate the charger would take
    # with no budget limit (0 while charging is disabled).
    budget_w: float | None = Field(default=None, alias="budgetW")
    charge_ceiling_w: float | None = Field(default=None, alias="chargeCeilingW")


class HybridRow(CamelModel):
    """The hybrid clock for one adapter at the chosen mode and workload."""

    adapter_id: str
    adapter_name: str
    recognized: bool
    battery_w: float = Field(alias="batteryW")  # 0 when the adapter covers it
    drain_pct_per_hour: float | None = Field(default=None, alias="drainPctPerHour")
    minutes_to_floor: float | None = Field(default=None, alias="minutesToFloor")


class Coverage(CamelModel):
    """One draw against one adapter (engine.coverage)."""

    cpu_w: float = Field(alias="cpuW")
    gpu_w: float = Field(alias="gpuW")
    system_w: float = Field(alias="systemW")  # rest of the machine + both chips
    headroom_w: float = Field(alias="headroomW")  # adapter watts left over
    shortfall_w: float = Field(alias="shortfallW")  # watts the pack must supply
    # Hours a full pack lasts to the hybrid floor at that shortfall; null when
    # the adapter covers the draw.
    hours_to_floor: float | None = Field(default=None, alias="hoursToFloor")


class CoverageRow(CamelModel):
    """One recognized adapter in the coverage table."""

    adapter_id: str
    adapter_name: str
    adapter_w: float = Field(alias="adapterW")
    # Graphics watts covered beside the processor at cpu_base_w: the adapter's
    # room, held to the most the machine allows.
    graphics_covered_w: float = Field(alias="graphicsCoveredW")
    # Adapter watts left after the rest of the machine and that processor draw.
    graphics_room_w: float = Field(alias="graphicsRoomW")
    game: Coverage
    full_load: Coverage
    # Watts left to charge the pack while the game runs.
    charge_w_game: float = Field(alias="chargeWGame")


class CoverageSweepCell(CamelModel):
    adapter_id: str
    shortfall_w: float = Field(alias="shortfallW")
    hours_to_floor: float | None = Field(default=None, alias="hoursToFloor")


class CoverageSweepPoint(CamelModel):
    """The coverage sum at one assumed graphics power, per adapter."""

    gpu_w: float = Field(alias="gpuW")
    # False when the maker's own limits rule this draw out.
    within_limits: bool
    cells: list[CoverageSweepCell]


class ProfileCoverage(CamelModel):
    """Which adapter covers one machine (GET /api/coverage)."""

    profile_id: str
    profile_name: str
    family: str
    gpu: str
    rest_w: float = Field(alias="restW")  # the profile's idle_w
    cpu_base_w: float = Field(alias="cpuBaseW")  # the profile's cpu_max_w
    gpu_max_w: float = Field(alias="gpuMaxW")  # the profile's gpu_tgp_w
    # The most graphics power allowed beside cpu_base_w.
    gpu_ceiling_w: float = Field(alias="gpuCeilingW")
    # The maker's cap on both chips together; null when it publishes none.
    combined_cap_w: float | None = Field(default=None, alias="combinedCapW")
    battery_wh: float = Field(alias="batteryWh")
    floor_pct: float
    thermal_mode: ThermalMode
    rows: list[CoverageRow]
    sweep: list[CoverageSweepPoint]
    # What is sourced and what is the twin's estimate, for the reader.
    note: str = ""


class Summary(CamelModel):
    adapter_w: float = Field(alias="adapterW")
    peak_system_w: float = Field(alias="peakSystemW")
    peak_hybrid_w: float = Field(alias="peakHybridW")  # max battery supplement
    hybrid_used: bool
    end_battery_pct: float
    regime: Regime  # "throttled" == unrecognized adapter
    # Illustrative ExpressCharge estimate; None when not charging.
    minutes_to_80_pct: float | None = Field(alias="minutesTo80Pct")
    # From the last hybrid state of the trace; null when none was hybrid.
    drain_pct_per_hour: float | None = Field(default=None, alias="drainPctPerHour")
    minutes_to_floor: float | None = Field(default=None, alias="minutesToFloor")
    notes: list[str] = Field(default_factory=list)


class SimulateResponse(CamelModel):
    profile: LaptopProfile
    scenario: Scenario
    adapter: AdapterOption
    summary: Summary
    trace: list[PowerState]
    # Optional drawing declarations (twinkit.viz) for the plug-in trace:
    # which trace fields the shared chart components draw.
    viz: Viz | None = None
    # Full-load hybrid clock per adapter, counted from the start battery level
    # (plug-in trace only).
    hybrid_table: list[HybridRow] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Failure scenario: charging diagnostics (additive — see app/diagnostics.py)
# ---------------------------------------------------------------------------

# Why the pack is taking less than the full constant-current rate right now.
# "none" is the only value that means nothing is limiting the charge.
ChargeLimiter = Literal[
    "none",         # charging at the full constant-current rate
    "charge-cap",   # a BIOS charge mode stopped the charge below 100%
    "taper",        # constant-voltage taper: the cells set the pace
    "budget",       # the adapter's watts are all going to the silicon
    "temperature",  # pack over its charge-temperature limit
    "adapter",      # adapter not recognized: the EC refuses to charge
    "full",         # charge terminated at 100%
]
ChargeMode = Literal["primarily-ac", "standard"]
TraceScenarioKind = Literal["baseline", "failure", "what-if"]


class DiagnosticState(PowerState):
    """A PowerState plus what the owner can read off the machine.

    Same energy invariant as its parent. The extra fields are the diagnostic
    walk's evidence: the BIOS adapter line, the battery status line, the pack temperature, and
    the single reason the charge is below the constant-current rate.
    """

    charge_limiter: ChargeLimiter = "none"
    charge_mode: ChargeMode = "standard"
    charge_cap_pct: float = Field(default=100.0, ge=0, le=100)
    pack_temp_c: float = Field(alias="packTempC")
    adapter_readout: str  # the BIOS "AC Adapter" line
    battery_readout: str  # the battery status line (BIOS / Windows); names no cause
    # Region ids drawn in the error colour; a subset of the anatomy's ids.
    failed_regions: list[str] = Field(default_factory=list)
    # The diagnostics walk carries no hybrid clock; keep it off the wire.
    drain_pct_per_hour: float | None = Field(
        default=None, alias="drainPctPerHour", exclude=True
    )
    minutes_to_floor: float | None = Field(
        default=None, alias="minutesToFloor", exclude=True
    )
    # Nor the battery clock or the granted budget (it swaps adapters mid-walk).
    dt_s: float | None = Field(default=None, alias="dtS", exclude=True)
    elapsed_s: float | None = Field(default=None, alias="elapsedS", exclude=True)
    budget_w: float | None = Field(default=None, alias="budgetW", exclude=True)
    charge_ceiling_w: float | None = Field(
        default=None, alias="chargeCeilingW", exclude=True
    )


class DiagnosticCheck(CamelModel):
    """One symptom of the walk: what is seen, what it means, what to do."""

    id: str
    phase: PowerPhase  # the trace phase that shows it
    limiter: ChargeLimiter
    symptom: str
    readout: str
    cause: str
    action: str


class TraceScenario(CamelModel):
    """A playable trace the simulate endpoint can serve (?scenario=<id>)."""

    id: str
    title: str
    kind: TraceScenarioKind
    summary: str
    phases: list[PowerPhase]
    hero_label: str
    checks: list[DiagnosticCheck] = Field(default_factory=list)
    sources: list["SourceLink"] = Field(default_factory=list)
    illustrative: str = ""


class DiagnosticResponse(SimulateResponse):
    """SimulateResponse whose trace carries the diagnostic fields."""

    trace: list[DiagnosticState]  # type: ignore[assignment]
    trace_scenario: TraceScenario


class EnduranceSummary(Summary):
    """Summary of the hybrid-endurance trace: the clock's answer.

    Times use the engine's estimated discharge efficiency and the pack's rated
    Wh; ``hybrid_minutes_ideal`` is the same stretch with no loss.
    """

    hybrid_wh_to_floor: float = Field(alias="hybridWhToFloor")
    hybrid_minutes_to_floor: float = Field(alias="hybridMinutesToFloor")
    hybrid_minutes_ideal: float = Field(alias="hybridMinutesIdeal")
    throttle_scale: float  # CPU and GPU watts after the floor / before it
    eta_discharge: float  # the estimate the minutes rest on


class EnduranceResponse(SimulateResponse):
    """SimulateResponse for the hybrid-endurance trace (app/endurance.py)."""

    summary: EnduranceSummary  # type: ignore[assignment]
    trace_scenario: TraceScenario


# ---------------------------------------------------------------------------
# Anatomy (mirrors R760/GPU anatomy shape)
# ---------------------------------------------------------------------------


class PhotoHotspot(CamelModel):
    """One part outlined on a photograph: a polygon for an anatomy region.

    ``points`` are ``[x, y]`` vertices in normalised photo coordinates — 0 to 1
    from the image's top-left corner — so they survive any resize. Authored
    with ``tools/hotspot_editor.html``; drawn by twin-ui's ``PhotoKey``.
    """

    region_id: str
    points: list[tuple[float, float]]


class Photo(CamelModel):
    """A photograph of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str
    hotspots: list[PhotoHotspot] | None = None


class Region(CamelModel):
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


class Anatomy(CamelModel):
    """One laptop interior, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    platform: str
    year: int
    width: float
    height: float
    regions: list[Region]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


# ---------------------------------------------------------------------------
# Use cases
# ---------------------------------------------------------------------------


class UseCaseStep(CamelModel):
    title: str
    body: str
    # Anatomy region ids this step touches (resolved by tests).
    region_ids: list[str] = Field(default_factory=list)


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    persona: str
    steps: list[UseCaseStep]
    outcome: str
    sources: list[SourceLink] = Field(default_factory=list)


TraceScenario.model_rebuild()
DiagnosticResponse.model_rebuild()
EnduranceResponse.model_rebuild()
