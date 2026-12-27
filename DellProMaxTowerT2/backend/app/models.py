"""Data models for the Dell Pro Max Tower T2 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, cpuWatts, dcWatts, headroomWatts,
overBudgetWatts, ...), so the React frontend can consume responses directly.
No field here camelizes ambiguously (no embedded digits or acronyms); check
frontend/src/types.ts by hand if you add one that might (see CLAUDE.md's
cross-cutting gotcha).

The subject is a fixed tower workstation: one Intel Core Ultra 200S desktop
processor, DDR5, PCIe slots, and a power supply chosen at purchase. The one
idea is **the power budget**: everything in the box is fed by one supply,
the supply has a rated output, and the sum of what the parts draw has to
stay under it on every step. The hero counter ``overBudgetWatts`` exists to
be zero. The supply is the part that decides which graphics cards the
machine can ever run, and it is decided on the order form.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "wall",      # the AC inlet: what the wall socket is asked for
    "supply",    # the power supply unit, with a rated DC output
    "rail",      # the 12 V distribution every part hangs off
    "cpu",       # the Intel Core Ultra 200S processor
    "gpu",       # the graphics card, the biggest consumer in a big build
    "slot",      # the PCIe x16 slot, which can deliver at most 75 W
    "aux",       # the auxiliary 12V-2x6 cable from the supply to the card
    "memory",    # DDR5 modules
    "storage",   # M.2 NVMe drives
    "board",     # motherboard, chipset, fans, ports: "the rest"
    "cooling",   # the CPU cooler
]

# Phases, in order. The machine starts, sits idle, then a render is prepared
# on the CPU, the graphics card ramps, both peak together (the moment the
# budget is tested), the job runs for hours (the long stage), and it ends.
BudgetPhase = Literal[
    "off",        # plugged in, switched off
    "power",      # the supply's main rails come up
    "post",       # firmware trains the DDR5 and finds the devices
    "boot",       # the operating system boots from NVMe
    "idle",       # desktop idle: the budget almost untouched
    "prepare",    # the CPU bursts to its turbo limit preparing the job
    "ramp",       # the graphics card climbs to its full board power
    "peak",       # CPU turbo and GPU full power at once: least headroom
    "sustained",  # hours of rendering at a continuous load
    "surge",      # only in ?scenario=surge: the card's 20 ms surge (DCI-273)
    "done",       # the job ends and the draw falls back to idle
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class TowerRegion(CamelModel):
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


class TowerAnatomy(CamelModel):
    """The tower drawn as a power map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[TowerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where coolant, power or data travels on the map, and the trace field
    # that says how much (twinkit.flow). Optional and additive.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class BudgetState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: BudgetPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # The three terms of the DC ledger, in watts (illustrative per step,
    # bounded by the parts' published limits).
    cpu_watts: int
    gpu_watts: int
    rest_watts: int
    # Their sum: what the supply has to deliver. Asserted equal on every step.
    dc_watts: int
    # The fitted supply's rated output. Constant: it was chosen at purchase.
    psu_rating_watts: int
    # Rating minus DC load. The visible number.
    headroom_watts: int
    # DC load above the rating. Exists to be zero.
    over_budget_watts: int = Field(ge=0, le=0)
    # DC load as a percentage of the rating.
    load_percent: int
    # The supply's conversion efficiency at this load, and what that makes
    # the wall draw: wall = DC / efficiency. The difference is heat in the
    # supply itself.
    efficiency_percent: float
    wall_watts: int
    loss_watts: int
    # Illustrative wall-clock seconds since the power button.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (hours of rendering) gets more.
    cycle_cost: int = 1


class FitRow(CamelModel):
    """The same peak arithmetic for another build: one supply, one CPU, one
    graphics card. ``fits`` is a sum compared with a rating, nothing more."""

    psu_id: str
    psu_name: str
    psu_rating_watts: int
    cpu_id: str
    cpu_name: str
    cpu_peak_watts: int
    gpu_id: str
    gpu_name: str
    gpu_peak_watts: int
    rest_watts: int
    peak_dc_watts: int
    headroom_watts: int       # negative when the build is over budget
    over_budget_watts: int    # zero when it fits
    fits: bool
    # True for the build the trace plays.
    fitted: bool = False


class EfficiencyPoint(CamelModel):
    """One point of the supply's efficiency curve (DCI-271). The page draws
    straight lines between the points, as ``engine.efficiency`` does."""

    load_percent: float
    efficiency_percent: float
    # True below 20% load, where 80 PLUS Platinum certifies nothing.
    estimated: bool


class BudgetResponse(CamelModel):
    trace: list[BudgetState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The peak-step arithmetic repeated for other supplies and cards.
    matrix: list[FitRow] = Field(default_factory=list)
    # The curve behind every step's efficiency, for the strip under the map.
    efficiency_curve: list[EfficiencyPoint] = Field(default_factory=list)
    # The trace page's landing prose, leveled like every other block of text
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class Scenario(CamelModel):
    """One selectable trace (``GET /api/scenarios``)."""

    id: str
    name: str
    summary: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell, Intel and NVIDIA jargon on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category lives in (ids from anatomy.py).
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
    narrative: list[str]  # paragraphs
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


class CurvePoint(CamelModel):
    """One point of a supply's efficiency curve. ``certified`` is false below
    20% load, where ``efficiency_high_percent`` is the other edge of the band."""

    dc_watts: float
    efficiency_percent: float
    efficiency_high_percent: float
    certified: bool


class EnergyCard(CamelModel):
    id: str
    name: str
    board_watts: int


class EnergyRow(CamelModel):
    """One supply under one build and one day. The wall, energy and difference
    fields are null when the supply does not fit the build."""

    psu_id: str
    psu_name: str
    psu_rating_watts: int
    fits: bool
    over_budget_watts: int
    reference: bool  # the smallest supply that fits this build
    idle_load_percent: float
    idle_wall_watts: float | None
    load_wall_watts: float | None
    annual_kwh: float | None
    # This supply minus the reference one; negative means it uses less.
    idle_diff_watts: float | None
    load_diff_watts: float | None
    annual_diff_kwh: float | None
    largest_card: EnergyCard | None
    curve: list[CurvePoint]


class IdleGap(CamelModel):
    """The largest supply against the reference one, at idle. ``watts`` is on
    the estimated curve; low and high are the two edges of the band."""

    small_psu_id: str
    large_psu_id: str
    watts: float
    low_watts: float
    high_watts: float
    idle_hours_kwh: float  # over the chosen idle hours in a year
    all_year_kwh: float    # idle for all 8,760 hours


class EnergyOption(CamelModel):
    id: str
    name: str
    watts: int


class EnergyResponse(CamelModel):
    cpu_id: str
    gpu_id: str
    idle_dc_watts: int
    load_dc_watts: int
    idle_hours: float
    load_hours: float
    days: int
    cpus: list[EnergyOption]
    gpus: list[EnergyOption]
    rows: list[EnergyRow]
    idle_gap: IdleGap | None  # null when only the largest supply fits
    title: str
    intro: str
    notes: str


# --- Spikes and the trip curve (DCI-273). Additive; the trace does not use it. --


class SpikeEstimate(CamelModel):
    """One input the spike arithmetic rests on, and where it came from."""

    name: str
    value: float
    unit: str
    estimated: bool
    source: str


class EnvelopeRow(CamelModel):
    """One row of Intel's power-excursion table (ATX 3 guide, Table 3-3)."""

    duration_ms: float
    small_percent: float  # supplies of 450 W or less, or without a 12V-2x6
    large_percent: float  # supplies over 450 W with a 12V-2x6
    duty_percent: float


class SpikeColumn(CamelModel):
    """One build at one spike length."""

    duration_ms: float
    #: Largest card multiple one spike of this length may reach before the
    #: modelled protection trips. None: no height trips in this time.
    protection_multiple: float | None
    #: Largest card multiple inside Intel's envelope, for the column of the
    #: table the supply's rating selects, and the percent of rating it is.
    envelope_percent: float
    envelope_multiple: float
    #: The other column of Intel's table, where the rating admits both
    #: readings (over 450 W, if the supply had no 12V-2x6 connector).
    envelope_other_percent: float | None = None
    envelope_other_multiple: float | None = None
    #: What PCI Express CEM 5.1 lets a card average over this interval, as a
    #: multiple of its sustained power.
    card_allowance: float
    #: Which of the two supply references is the lower at this length.
    binding: Literal["protection", "envelope"]
    #: True when a card using its whole allowance would trip the modelled
    #: protection, and when it would leave Intel's envelope.
    allowance_trips_protection: bool
    allowance_outside_envelope: bool


class SpikeCurvePoint(CamelModel):
    duration_ms: float
    protection_multiple: float | None
    envelope_multiple: float
    card_allowance: float


class CriticalDuration(CamelModel):
    multiple: float
    #: How long a spike of this height lasts before the trip. None: never.
    duration_ms: float | None


class TrainPeak(CamelModel):
    """A card that spikes again and again while its average stays at board
    power: what the protection sees on the first spike and once settled."""

    multiple: float
    spike_ms: float
    period_ms: float
    low_multiple: float
    first_peak_watts: float
    settled_peak_watts: float
    settled_percent_of_rating: float
    trips: bool


class SpikeBuild(CamelModel):
    psu_id: str
    psu_name: str
    psu_rating_watts: int
    cpu_id: str
    cpu_name: str
    cpu_peak_watts: int
    gpu_id: str
    gpu_name: str
    gpu_peak_watts: int
    rest_watts: int
    base_watts: int
    load_percent: float
    #: Trip point less the steady load: the surplus the protection tolerates
    #: for ever.
    margin_watts: float
    steady_multiple: float
    envelope_column: Literal["small", "large"]
    #: Which column of the card table applies: total card power for cards
    #: over 75 W, the slot's 12 V rail for the rest.
    card_column: Literal["total", "slot"]
    fitted: bool
    columns: list[SpikeColumn]
    curve: list[SpikeCurvePoint]
    critical: list[CriticalDuration]
    trains: list[TrainPeak]
    #: The lowest trip point that would ride through Intel's test with the
    #: same filter, for this supply's column of the table, and the trip curve
    #: at the four lengths under that looser protection.
    passing_threshold: float
    passing_multiples: list[float | None]
    passing_allowance_trips: bool
    finding: str


class SweepCell(CamelModel):
    psu_id: str
    cpu_id: str
    gpu_id: str
    multiples: list[float | None]


class SweepRow(CamelModel):
    """The table again under one other guess at the protection."""

    threshold: float
    tau_ms: float
    is_default: bool
    #: Would a supply with this protection ride through Intel's test cycle,
    #: for each column of the table?
    passes_small_test: bool
    passes_large_test: bool
    cells: list[SweepCell]


class ExcursionTestPeak(CamelModel):
    """What the modelled protection sees during one row of Intel's test."""

    duration_ms: float
    duty_percent: float
    small_peak: float  # multiples of rating
    large_peak: float
    small_trips: bool
    large_trips: bool


class MinimumThreshold(CamelModel):
    tau_ms: float
    small: float
    large: float


class SurgeExample(CamelModel):
    psu_rating_watts: int
    multiple: float
    duration_ms: float
    base_watts: int
    spike_watts: float
    filtered_peak_watts: float
    threshold_watts: float
    trips: bool
    text: str


class DroopRow(CamelModel):
    capacitance_microfarads: float
    volts: float
    within_regulation: bool
    estimated: bool


class SpikesResponse(CamelModel):
    title: str
    intro: str
    threshold: float
    tau_ms: float
    durations_ms: list[float]
    builds: list[SpikeBuild]
    envelope: list[EnvelopeRow]
    envelope_source: str
    card_source: str
    sweep: list[SweepRow]
    test_peaks: list[ExcursionTestPeak]
    minimum_thresholds: list[MinimumThreshold]
    surge: SurgeExample
    droop_surplus_watts: float
    droop_duration_ms: float
    droop_limit_volts: float
    droop: list[DroopRow]
    estimates: list[SpikeEstimate]
    notes: str


# --- the Pro Precision 7 T1 (DCI-297) ---------------------------------------------


class T1Cell(CamelModel):
    """One build's ledger at one rest-of-machine figure."""

    rest_watts: int
    # Rating less card less rest: what is left for the processor.
    allowance_watts: int
    # Turbo watts the allowance does not cover.
    turbo_held_watts: int
    # The allowance is under the processor's base power.
    refused: bool
    # The processor in the ledger: full turbo, or clamped when enforced.
    cpu_peak_watts: int
    dc_watts: int
    headroom_watts: int
    over_budget_watts: int


class T1Row(CamelModel):
    supply_id: str
    supply_name: str
    rating_watts: int
    card_id: str
    card_name: str
    card_watts: int
    coming_soon: bool
    cells: list[T1Cell]


class T1Preset(CamelModel):
    id: str
    name: str
    supply_name: str
    cpu_name: str
    cpu_base_watts: int
    # None, with ``cell``, where Intel's maximum turbo was not read.
    cpu_turbo_watts: int | None
    card_name: str
    allowance_watts: int
    cell: T1Cell | None


class T1Comparison(CamelModel):
    machine: str
    supply_name: str
    rating_watts: int
    cpu_name: str
    card_name: str
    cell: T1Cell


class T1Efficiency(CamelModel):
    """Bronze against Platinum at one DC load, on the 80 PLUS minimums."""

    dc_watts: int
    platinum_load_percent: float
    platinum_efficiency_percent: float
    platinum_wall_watts: float
    bronze_load_percent: float
    bronze_efficiency_percent: float
    bronze_wall_watts: float
    difference_watts: float
    hours_per_year: int
    kwh_per_year: float


class T1Fact(CamelModel):
    label: str
    value: str
    source: str
    url: str
    estimated: bool = False


class T1Response(CamelModel):
    title: str
    intro: str
    # False: the turbo is reported. True: clamped to the allowance (opt-in).
    enforce: bool
    rule: str
    cpu_name: str
    cpu_base_watts: int
    cpu_turbo_watts: int
    rests_watts: list[int]
    rows: list[T1Row]
    presets: list[T1Preset]
    comparison: T1Comparison
    efficiency: T1Efficiency
    facts: list[T1Fact]
    not_published: list[str]
    notes: str
