"""Data models for the NVIDIA Jetson Orin Nano Super Developer Kit twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, moduleWatts, tokensPerSecond, ...),
so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counters and the fields with embedded
units are pinned with explicit aliases so a change to the alias generator
cannot silently rename them. The other fields were checked by hand against
``frontend/src/types.ts``.

The subject is one session on a developer kit whose "Super" upgrade was a
software update. A power mode is a row in a table that software keeps: a
watt budget for the module and the clock caps that hold the module inside
it. The trace runs one small language model in the 15 W mode, switches to
the 25 W mode with one command, runs the same model again, and switches
back, and it keeps two ledgers while it does: the module's watts against
the mode's budget, and the parts list against itself.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    # Software: what the Super update changed
    "os",         # JetPack: the Linux image and NVIDIA's libraries
    "mode",       # one row of the power-mode table
    "governor",   # nvpmodel: the tool that applies a row
    # Hardware: what the Super update did not change
    "cpu",        # six Arm Cortex-A78AE cores
    "gpu",        # the Ampere-architecture GPU
    "memory",     # 8 GB of LPDDR5, shared by CPU and GPU
    "regulator",  # the module's power-management chip and rails
    "storage",    # the microSD slot and the M.2 NVMe slots
    "cooling",    # the heatsink and fan
    "power",      # the DC jack
    "io",         # ports, camera connectors, the 40-pin header
]

# Where a region lives. ``software`` is settings and code; ``module`` is the
# Jetson Orin Nano 8GB module; ``carrier`` is the reference carrier board it
# plugs into. The renderer outlines each zone from this field, and the engine
# builds the parts list from the two hardware zones, so the boundary the twin
# is about is data.
Zone = Literal["software", "module", "carrier"]

# One session, in order. Phases never regress.
ModePhase = Literal[
    "off",      # unpowered; the parts list is read
    "boot",     # boots into the stored 15 W mode
    "load",     # the model is read into the shared 8 GB
    "low",      # generating in the 15 W mode
    "switch",   # one command: the 25 W row is applied
    "high",     # the same model, the same parts, the 25 W mode
    "steady",   # ten minutes on: thermal steady state
    "restore",  # one command back to 15 W
    # The model-does-not-fit failure scenario's own phases (app/scenarios.py).
    "attempt",   # a model larger than the pool is offered at 15 W
    "retry",     # the same model is offered again at 25 W
    "fallback",  # a model that fits is loaded and generates
    # The fan-stops failure scenario's own phases.
    "fan-stop",  # the fan stops; the heatsink is on its own
    "climb",     # two minutes on, still at the row's full draw
    "trip",      # the software-throttling trip point is reached
    "retreat",   # the 15 W row, which the bare heatsink can carry
]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class KitRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Software, the module, or the carrier board.
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class KitAnatomy(CamelModel):
    """The kit and the table that governs it, annotated.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[KitRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerMode(CamelModel):
    """One row of the power-mode table (NVIDIA's Jetson Linux Developer
    Guide, r36.4.3, Jetson Orin Nano 8GB)."""

    id: str
    name: str
    # The id ``nvpmodel -m`` takes within its configuration.
    nvpmodel_id: int
    # ``original`` is the table shipped before the Super update; ``super``
    # is the table the update installed.
    config: Literal["original", "super"]
    # The module power budget in watts; None for MAXN SUPER, which has none.
    budget_watts: float | None
    cpu_cores_online: int
    cpu_max_mhz: float = camel("cpuMaxMhz")
    gpu_max_mhz: float = camel("gpuMaxMhz")
    memory_max_mhz: float = camel("memoryMaxMhz")
    # The map region that draws this row, when the map draws it.
    region_id: str | None = None
    # The most tokens per second the row's memory clock allows the trace's
    # model (``engine.token_ceiling``). Filled by ``engine.mode_table``.
    ceiling_tok_s: float | None = camel("ceilingTokS", default=None)


class RateRow(CamelModel):
    """One column of the two-roof chart: a Super-table row."""

    mode_id: str
    name: str
    gpu_max_mhz: float = camel("gpuMaxMhz")
    memory_max_mhz: float = camel("memoryMaxMhz")
    bandwidth_gb_s: float = camel("bandwidthGbS")
    # The memory ceiling with the twin's weights, and with the smaller ones.
    ceiling_tok_s: float = camel("ceilingTokS")
    ceiling_small_tok_s: float = camel("ceilingSmallTokS")
    # The straight line on the GPU clock (``engine.token_rate``).
    gpu_line_tok_s: float = camel("gpuLineTokS")
    # NVIDIA's published figure for the row, where there is one.
    measured_tok_s: float | None = camel("measuredTokS", default=None)
    # The competing estimate for a row with no figure: NVIDIA's figure for
    # the row with the same memory clock.
    memory_ruled_tok_s: float | None = camel("memoryRuledTokS", default=None)


class RateRoof(CamelModel):
    """The memory ceiling drawn against the GPU-clock line."""

    weights_gb: float = camel("weightsGb")
    smaller_weights_gb: float = camel("smallerWeightsGb")
    rows: list[RateRow]
    title: str
    caption: str


class DecodeConstant(CamelModel):
    """One input of the decode-time model, with where it came from."""

    value: float
    unit: str
    source: str
    estimated: bool


class DecodeModel(CamelModel):
    """The inputs of ``decode.decode_time``: bytes read per token and the
    two fitted amounts of work."""

    weight_gb: DecodeConstant = camel("weightGb")
    # Bytes read per token over the weights' size (1 / the achieved share
    # of peak bandwidth).
    bytes_scale: DecodeConstant = camel("bytesScale")
    g_s_mhz: DecodeConstant = camel("gSMhz")
    h_s_mhz: DecodeConstant = camel("hSMhz")
    kv_bytes_per_ctx_token: DecodeConstant = camel("kvBytesPerCtxToken")


class RateBreakdown(CamelModel):
    """Where one token's time goes in a row, by the decode-time model."""

    mode_id: str = camel("modeId")
    name: str
    memory_max_mhz: float = camel("memoryMaxMhz")
    gpu_max_mhz: float = camel("gpuMaxMhz")
    cpu_max_mhz: float = camel("cpuMaxMhz")
    bandwidth_gb_s: float = camel("bandwidthGbS")
    memory_ms: float = camel("memoryMs")
    gpu_ms: float = camel("gpuMs")
    cpu_ms: float = camel("cpuMs")
    total_ms: float = camel("totalMs")
    rate: float
    # The lowest and highest rate over the fits that hold both published
    # points within the limit.
    rate_low: float = camel("rateLow")
    rate_high: float = camel("rateHigh")
    # NVIDIA's figure for the row, and the trace's straight line.
    measured_tok_s: float | None = camel("measuredTokS", default=None)
    gpu_line_tok_s: float | None = camel("gpuLineTokS", default=None)
    # Illustrative module watts of the trace's generation step in this
    # row, and the energy per token they give. None where the trace never
    # generates in the row.
    module_watts: float | None = camel("moduleWatts", default=None)
    joules_per_token: float | None = camel("joulesPerToken", default=None)


class GainSplit(CamelModel):
    """A gain between two rows, split between the memory clock and the GPU
    clock (two-factor Shapley shares of the log of the gain)."""

    before_id: str = camel("beforeId")
    after_id: str = camel("afterId")
    gain: float
    memory_share: float = camel("memoryShare")
    gpu_share: float = camel("gpuShare")


class ContextRow(CamelModel):
    """Rates with a context of ``context`` tokens in the cache."""

    context: int
    bytes_gb: float = camel("bytesGb")
    rates: dict[str, float]


class DecodeFitRow(CamelModel):
    """One fit: a bytes-per-token figure and what it implies."""

    label: str
    bytes_gb: float = camel("bytesGb")
    g_s_mhz: float = camel("gSMhz")
    h_s_mhz: float = camel("hSMhz")
    residual_original: float = camel("residualOriginal")
    residual_maxn: float = camel("residualMaxn")
    rate_15w: float = camel("rate15w")
    rate_25w: float = camel("rate25w")
    ratio: float
    # Whether both published points are held within the limit.
    admitted: bool


class DecodeReport(CamelModel):
    """``GET /api/decode``: the decode-time model beside the trace's line."""

    title: str
    caption: str
    # The sentence about the 1.37 GB the two published rates imply.
    tension: str
    model: DecodeModel
    rows: list[RateBreakdown]
    splits: list[GainSplit]
    contexts: list[ContextRow]
    fits: list[DecodeFitRow]
    exact_fit_gb: float = camel("exactFitGb")
    envelope_low_gb: float = camel("envelopeLowGb")
    envelope_high_gb: float = camel("envelopeHighGb")
    residual_limit: float = camel("residualLimit")
    # The 25 W over 15 W ratio by this model and by the trace's line.
    ratio_model: float = camel("ratioModel")
    ratio_line: float = camel("ratioLine")
    # Energy per token at 25 W over 15 W, less one, by each.
    energy_premium_model: float = camel("energyPremiumModel")
    energy_premium_line: float = camel("energyPremiumLine")
    # The variant where memory and GPU time overlap.
    overlapped_bytes_gb: float = camel("overlappedBytesGb")
    overlapped_rate_25w: float = camel("overlappedRate25w")
    overlapped_ratio: float = camel("overlappedRatio")
    sources: list[SourceLink] = Field(default_factory=list)


class ModeState(CamelModel):
    """One stretch of the session at constant draw; pure data for the
    renderer."""

    step: int
    phase: ModePhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    powered: bool
    # The mode in force (stored on disk, so it has a value while off).
    power_mode: str
    nvpmodel_id: int
    mode_budget_watts: float = Field(ge=0)
    cpu_cores_online: int = Field(ge=0)
    cpu_max_mhz: float = camel("cpuMaxMhz", ge=0)
    gpu_max_mhz: float = camel("gpuMaxMhz", ge=0)
    memory_max_mhz: float = camel("memoryMaxMhz", ge=0)
    # The module ledger's four columns. Illustrative.
    cpu_watts: float = Field(ge=0)
    gpu_watts: float = Field(ge=0)
    memory_watts: float = Field(ge=0)
    soc_watts: float = Field(ge=0)
    # Their sum, computed by the engine's ledger.
    module_watts: float = Field(ge=0)
    # Budget minus draw.
    headroom_watts: float
    # Hero counter: module watts above the mode's budget. Computed by the
    # ledger as max(0, draw - budget), and zero on every step.
    watts_over_mode_budget: float = camel("wattsOverModeBudget", ge=0)
    # Hero counter: parts added to or removed from the parts list since the
    # first step. Computed by comparing parts lists, and zero on every step.
    hardware_changed: int = camel("hardwareChanged", ge=0)
    # Its counterpart, which is allowed to move: settings that differ from
    # the mode the kit booted in.
    settings_changed: int = camel("settingsChanged", ge=0)
    # Number of parts on the list, for the record.
    parts_count: int = Field(ge=0)
    # What the carrier board draws on top (fan, drive, ports). Illustrative.
    carrier_watts: float = Field(ge=0)
    kit_watts: float = Field(ge=0)
    # Generation rate for the model in the trace; 0 when not generating.
    tokens_per_second: float = Field(ge=0)
    # Rate over module watts: the figure that gets worse in the higher mode.
    tokens_per_joule: float = Field(ge=0)
    # The memory ledger, in GB. Total is sourced; the uses are illustrative.
    memory_total_gb: float = camel("memoryTotalGb", ge=0)
    memory_used_gb: float = camel("memoryUsedGb", ge=0)
    memory_free_gb: float = camel("memoryFreeGb")
    # Illustrative junction temperature, and whether it has reached the
    # software throttling trip point (99 C, sourced).
    junction_temp_c: float = camel("junctionTempC")
    throttled: bool
    fan_percent: int = Field(ge=0, le=100)
    # Minutes since power-on, at the end of this stretch. Illustrative.
    elapsed_minutes: float = Field(ge=0)
    # UI dwell ticks; the thermal steady state gets the most.
    cycle_cost: int = 1
    # Failure-scenario fields (app/scenarios.py); each sits at its
    # nothing-is-wrong default on every step of the happy path.
    # What the offered model would need resident, system included, in GB.
    # Zero when no load is being attempted.
    memory_requested_gb: float = camel("memoryRequestedGb", default=0.0, ge=0)
    # The request minus the pool, floored at zero: the memory ledger's
    # ``over`` column for the request.
    memory_short_gb: float = camel("memoryShortGb", default=0.0, ge=0)
    # Loads refused so far in the session.
    loads_refused: int = Field(default=0, ge=0)
    # The model resident or on offer at this step; empty before any.
    model_name: str = ""


class PowerModeResponse(CamelModel):
    trace: list[ModeState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    modes: list[PowerMode]
    memory_total_gb: float = camel("memoryTotalGb")
    throttle_trip_c: float = camel("throttleTripC")
    intro_title: str = ""
    intro: str = ""
    # Which scenario this trace is; "healthy" is the original session.
    scenario: str = "healthy"
    # Memory ceiling against GPU-clock line, for the healthy session's model.
    rate_roof: RateRoof | None = None


class Scenario(CamelModel):
    """One selectable trace. ``sources`` back the failure's behaviour."""

    id: str
    name: str
    summary: str
    # Page prose that belongs to the scenario, leveled like the step text:
    # the heading and paragraph over the map, and the note under the
    # telemetry rows saying what is documented and what is this twin's
    # reading.
    intro_title: str = ""
    intro: str = ""
    telemetry_note: str = ""
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)
