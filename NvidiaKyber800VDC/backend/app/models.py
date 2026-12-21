"""Data models for the NVIDIA 800 VDC / Kyber power-path twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, busbarAmps, inRackAcDcConversions,
cfBusbarAmps, ...), so the React frontend can consume responses directly.
``conductor_mm2`` camelizes to ``conductorMm2``, which is what
frontend/src/types.ts expects (checked in tests/test_engine.py).

The subject is NVIDIA's 800 V DC power architecture for megawatt-class AI
racks, and Kyber, the rack NVIDIA announced it for. It is announced, not in
volume service: NVIDIA's posts date full-scale 800 VDC production to Kyber
in 2027, and July 2026 press reports put Kyber in 2028. The one idea: raise
the voltage and delete the conversions. A megawatt at 54 V is about 18,500
amps on the rack busbar; the same megawatt at 800 V is 1,250. The trace
follows one megawatt from the grid to a GPU as a ledger of stages (in = out
+ loss, exactly), beside a 54 V counterfactual of the same megawatt.
``in_rack_ac_dc_conversions`` exists to be 0: it is counted from the stage
table, and the counterfactual's count is 1.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "grid",        # medium-voltage AC arriving from the utility
    "acdc",        # the one AC-to-DC conversion: the perimeter rectifier
    "protection",  # DC protection: insulation monitoring, precharge, breaking
    "busway",      # the 800 V DC row busway
    "storage",     # energy storage attached directly to the DC bus
    "feed",        # the rack's two-conductor 800 V feed
    "busbar",      # the in-rack busbar at 800 V
    "dcdc",        # the 64:1 step-down beside the load (800 V to 12 V)
    "vrm",         # the final regulator at the chip (12 V to under 1 V)
    "load",        # the GPUs
    "ghost",       # the 54 V counterfactual's parts, drawn where they would be
]

# Where a region or a ledger stage sits. The lesson is which zone holds the
# AC-to-DC conversion: the facility, never the rack.
Zone = Literal["facility", "row", "rack"]

# What a ledger stage does to the power passing through it.
StageKind = Literal[
    "transform",  # AC to AC through a magnetic transformer
    "acdc",       # AC to DC (rectification)
    "dcac",       # DC to AC (inversion)
    "dcdc",       # DC to DC
    "conductor",  # no conversion: a busway or busbar with resistive loss
]

# Stage kinds that count as a conversion (a transformer and a conductor do
# not: nothing is switched and the kind of current does not change).
CONVERSION_KINDS: frozenset[str] = frozenset({"acdc", "dcac", "dcdc"})

# Bring-up phases, in order: the megawatt's path energised from the grid
# inward. The protection check comes before the bus is live because direct
# current has no zero crossing to help a breaker.
PowerPathPhase = Literal[
    "off",       # nothing energised
    "grid",      # medium-voltage AC present at the perimeter
    "rectify",   # the one AC-to-DC conversion, in the facility
    "protect",   # insulation check and precharge: the long stage
    "busway",    # 800 V DC on the row busway, storage on the bus
    "rack",      # two conductors into the rack; no power shelf
    "stepdown",  # 64:1 to 12 V beside the load, at light load
    "load",      # one megawatt on the busbar
    "steady",    # steady state: the ledger closes
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PathRegion(CamelModel):
    id: str
    kind: RegionKind
    zone: Zone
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


class PathAnatomy(CamelModel):
    """The power path, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PathRegion]
    # Region ids in the order the megawatt passes through them, grid to GPU.
    # The view draws the connectors from this list; ghosts are never on it.
    power_path: list[str]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where coolant, power or data travels on the map, and which trace
    # field says how much (future_enhancements/11). Optional: empty draws
    # the map exactly as before.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class LedgerRow(CamelModel):
    """One stage of a power path: ``in_watts == out_watts + loss_watts``."""

    id: str
    label: str
    kind: StageKind
    zone: Zone
    from_label: str
    to_label: str
    in_watts: int = Field(ge=0)
    out_watts: int = Field(ge=0)
    loss_watts: int = Field(ge=0)
    # Illustrative efficiency in parts per thousand; None for a conductor,
    # whose loss is computed from its resistance instead.
    efficiency_permille: int | None = None
    # The anatomy region this stage is drawn as, if it is drawn.
    region_id: str | None = None


class PowerPathState(CamelModel):
    """One step of the megawatt's path coming alive; pure data."""

    step: int
    phase: PowerPathPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # Volts on the row busway and the rack busbar: 0, then 800.
    bus_volts: int = Field(ge=0)
    # True once insulation has been checked and the bus precharged.
    insulation_verified: bool = False
    # Power entering the rack busbar. The megawatt both architectures share.
    busbar_watts: int = Field(ge=0)
    # Power drawn from the grid for that busbar power, by the 800 V ledger.
    grid_watts: int = Field(ge=0)
    # Power that reaches the silicon after every stage.
    delivered_watts: int = Field(ge=0)
    # Sum of every stage's loss. grid == delivered + loss, exactly.
    loss_watts: int = Field(ge=0)
    # Current on the rack busbar: busbar_watts / 800.
    busbar_amps: float = Field(ge=0)
    # Conversions (AC-DC, DC-AC, DC-DC) between the grid and the silicon,
    # counted from the stage table. A property of the design, so constant.
    conversion_stages: int = Field(ge=0)
    # AC-to-DC conversions inside the compute rack. Exists to be 0.
    in_rack_ac_dc_conversions: int = Field(ge=0)
    # Copper cross-section of one busbar conductor sized for the rated
    # megawatt at an illustrative current density. A design value: constant.
    conductor_mm2: float = Field(ge=0)
    # Copper in the rack's busbar pair at that cross-section (illustrative).
    busbar_copper_kg: float = Field(ge=0)
    # The 54 V counterfactual: the same busbar power through today's path.
    cf_grid_watts: int = Field(ge=0)
    cf_loss_watts: int = Field(ge=0)
    cf_busbar_amps: float = Field(ge=0)
    cf_conversion_stages: int = Field(ge=0)
    cf_in_rack_ac_dc_conversions: int = Field(ge=0)
    cf_conductor_mm2: float = Field(ge=0)
    cf_busbar_copper_kg: float = Field(ge=0)
    # Illustrative wall-clock seconds since energisation began.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (insulation check and precharge) gets
    # the most.
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The constants the trace is computed from, so the UI need not repeat
    them. Stage efficiencies, current density and busbar length are
    illustrative; the two voltages are the architectures' own."""

    rated_busbar_watts: int
    bus_volts: int
    cf_bus_volts: int
    current_density_a_per_mm2: float
    busbar_length_m: float
    grid_watts: int
    cf_grid_watts: int
    delivered_watts: int
    cf_delivered_watts: int
    # End-to-end efficiency at the rated megawatt, percent, one decimal.
    end_to_end_percent: float
    cf_end_to_end_percent: float


class BusbarCrossSection(CamelModel):
    """What the cross-section drawing needs beyond the trace states."""

    # The voltage of the solid square's busbar (800, or a lab run's own) and
    # of the dashed one (54).
    volts: int
    cf_volts: int
    # I squared R in each busbar pair at each trace step's busbar power,
    # whole watts. Index = step.
    loss_watts: list[int] = Field(default_factory=list)
    cf_loss_watts: list[int] = Field(default_factory=list)
    # The 54 V pair's loss at the rated megawatt: the glow's full scale.
    reference_loss_watts: int
    # Rated current of one design over the other: the ratio of the two
    # areas, since both are sized at one current density.
    current_ratio: float
    # The illustrative sizing rule, so the drawing can say what it assumed.
    current_density_a_per_mm2: float
    busbar_length_m: float
    # One leveled sentence on why the 54 V bar cannot simply be thinner.
    caption: str = ""


class PowerPathResponse(CamelModel):
    trace: list[PowerPathState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # Both ledgers at the rated megawatt, stage by stage.
    ledger: list[LedgerRow] = Field(default_factory=list)
    cf_ledger: list[LedgerRow] = Field(default_factory=list)
    arithmetic: Arithmetic | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The two busbars' copper for the to-scale cross-section drawing
    # (``app/crosssection.py``): the busbar's own loss per step, the glow's
    # full scale and a leveled caption. Optional, so an older response
    # draws the map with no cross-section.
    cross_section: BusbarCrossSection | None = None


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the energisation or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class RectifierTripState(PowerPathState):
    """One step of the rectifier-trips trace: a power-path state plus what
    the trip adds. Its phases are the scenario's own."""

    phase: str  # type: ignore[assignment]
    # Regions running short at this step: drawn in the error colour.
    failed_regions: list[str] = Field(default_factory=list)
    rectifier_modules_total: int = Field(ge=1)
    rectifier_modules_online: int = Field(ge=0)
    # Busbar power the modules still online can carry.
    rectifier_capacity_watts: int = Field(ge=0)
    # Power the DC-bus storage is supplying at the rack's input. A source
    # row of the ledger beside the grid.
    storage_watts: int = Field(ge=0)
    # grid + storage: everything entering the path.
    supply_watts: int = Field(ge=0)
    # supply - delivered - loss. Exists to be zero.
    ledger_gap_watts: int = Field(ge=0, le=0)
    # How far delivered power is below the full-load figure.
    delivered_shortfall_watts: int = Field(ge=0)


class ScenarioPowerPathResponse(PowerPathResponse):
    """``GET /api/powerpath?scenario=<id>``: the same shape, plus which
    scenario, with the failure states."""

    scenario: ScenarioInfo
    trace: list[RectifierTripState]  # type: ignore[assignment]


# --- the lab inputs (future_enhancements/27) ---------------------------------


class Scenario(CamelModel):
    """What a learner sets: the distribution voltage, the four stage
    efficiencies (parts per thousand) and the power entering the rack busbar.

    The defaults are the energisation trace's own values, so ``Scenario()``
    is the path ``GET /api/powerpath`` plays. Every efficiency is
    illustrative, as on the default path. The voltage tops out at the
    announced architecture's 800 V.
    """

    bus_volts: int = Field(800, ge=48, le=800)
    busbar_watts: int = Field(1_000_000, ge=0, le=1_000_000)
    rectifier_permille: int = Field(985, ge=950, le=995)
    busway_permille: int = Field(995, ge=980, le=999)
    dcdc_permille: int = Field(975, ge=950, le=990)
    vrm_permille: int = Field(920, ge=880, le=950)


class RunState(PowerPathState):
    """One step of a learner's run: the same fields as the default trace."""


class RunSummary(CamelModel):
    """The run's steady state, read off its ledger. The labs grade these
    and the trace's last step, nothing else."""

    bus_volts: int
    busbar_watts: int
    grid_watts: int
    delivered_watts: int
    loss_watts: int
    busbar_loss_watts: int
    # grid minus delivered minus every stage's loss. It exists to be 0.
    ledger_gap_watts: int
    busbar_amps: float
    conductor_mm2: float
    busbar_copper_kg: float
    end_to_end_percent: float
    # Parts per thousand added to stage efficiencies above the default
    # path's: all four stages, the two before the busbar, the two after.
    points_spent: int
    upstream_points: int
    downstream_points: int


class RunResponse(PowerPathResponse):
    """``POST /api/powerpath``: a learner's scenario through the same
    ledger, in the same shape as the default trace."""

    trace: list[RunState]  # type: ignore[assignment]
    inputs: Scenario
    summary: RunSummary


class Explain(CamelModel):
    """One equation the labs test, with the prose that explains it."""

    id: str
    title: str
    equation: str
    explanation: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to data-centre power;
    # spell out the jargon (SST, busway, LLC, VRM, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Anatomy regions this category slots into (ids from anatomy.py).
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


# --- the power swing on the DC bus (DCI-043, app/swing.py) --------------------


class SwingPresetInfo(CamelModel):
    id: str
    name: str
    summary: str


class SwingSegment(CamelModel):
    seconds: float
    watts: float


class SwingSample(CamelModel):
    """One instant of the periodic steady state. Powers are what each layer
    supplies (positive) or absorbs (negative); energies are measured from
    each layer's own lowest point of the period."""

    t: float
    load_watts: float
    grid_watts: float
    capacitor_watts: float
    supercapacitor_watts: float
    battery_watts: float
    capacitor_joules: float
    supercapacitor_joules: float
    battery_joules: float
    # The capacitor's voltage, which is the bus voltage: sqrt(Vmin^2 + 2E/C).
    bus_volts: float


class SwingLayer(CamelModel):
    """One storage layer: what the model computes, then what it implies."""

    kind: str
    label: str
    # The band this layer covers, in words, and whose band edges they are.
    band: str
    tau_seconds: float
    swing_joules: float
    peak_watts: float
    # Capacitor only.
    farads: float | None = None
    stored_at_v_max_joules: float | None = None
    supplies_if_usable: int | None = None
    supplies_if_total: int | None = None
    # Supercapacitor and battery: rainflow cycles per year, and the rated
    # energy each constraint asks for. All life coefficients illustrative.
    cycles_per_year: float | None = None
    depth_limit: float | None = None
    rated_for_energy_joules: float | None = None
    life_n_ref: float | None = None
    life_k: float | None = None
    life_k_alt: float | None = None
    rated_for_life_joules: float | None = None
    rated_for_life_alt_joules: float | None = None
    rated_joules: float | None = None
    binding: str | None = None
    # Peak power over rated energy, per hour: how hard the layer is driven.
    implied_c_rate: float | None = None
    note: str = ""


class SwingTauRow(CamelModel):
    """One storage behind one filter of this time constant."""

    tau_seconds: float
    grid_pp_watts: float
    storage_swing_joules: float


class SwingHarmonic(CamelModel):
    n: int
    hertz: float
    load_watts: float
    grid_watts: float


class SwingProvenance(CamelModel):
    # "nvidia" | "twin" | "illustrative"
    basis: str
    title: str
    text: str


class SwingResponse(CamelModel):
    preset: SwingPresetInfo
    presets: list[SwingPresetInfo]
    intro_title: str
    intro: str
    # The load: one period, piecewise constant.
    segments: list[SwingSegment]
    period_seconds: float
    periods_shown: int
    p_hi_watts: float
    p_lo_watts: float
    mean_watts: float
    load_pp_watts: float
    # The grid, behind all three layers.
    grid_tau_seconds: float
    grid_pp_watts: float
    grid_min_watts: float
    grid_max_watts: float
    # All three layers taken together: tau_g times the grid's peak-to-peak.
    total_swing_joules: float
    # What storage would swing if the grid drew only the mean.
    full_swing_joules: float
    v_nominal: float
    v_min: float
    v_max: float
    design_years: float
    layers: list[SwingLayer]
    tau_table: list[SwingTauRow]
    harmonics: list[SwingHarmonic]
    samples: list[SwingSample]
    provenance: list[SwingProvenance]
    limits: list[str]


# --- A short on the DC bus (TI-044) ------------------------------------------


class FaultSample(CamelModel):
    t: float
    current_amps: float
    stiff_bus_amps: float
    bus_volts: float
    row_volts: float


class FaultDevice(CamelModel):
    """One branch device clearing on its own, with nothing above it."""

    id: str
    label: str
    trip_seconds: float
    peak_amps: float
    amps_at_trip: float
    let_through: float
    bus_volts: float
    row_volts: float
    estimate: bool
    note: str


class FaultRowDevice(CamelModel):
    id: str
    label: str
    trip_seconds: float


class FaultSelectivity(CamelModel):
    device: str
    row: str
    selective: bool


class FaultOutcome(CamelModel):
    """A branch device, a row device and the neighbours' hold-up, together."""

    device: str
    row: str
    ride_ms: float
    clear_seconds: float
    cleared_by: Literal["branch", "row"]
    selective: bool
    peak_amps: float
    let_through: float
    bus_volts: float
    row_volts: float
    below_minimum_ms: float
    racks_down: int
    summary: str


class FaultConstant(CamelModel):
    label: str
    value: float
    unit: str
    estimate: bool
    source: str


class FaultProvenance(CamelModel):
    basis: Literal["nvidia", "computed", "illustrative"]
    title: str
    text: str


class FaultResponse(CamelModel):
    device: str
    row: str
    ride_ms: float
    inductance_uh: float
    inductance_choices_uh: list[float]
    ride_choices_ms: list[float]
    bus_volts: int
    min_volts: float
    slope_amps_per_us: float
    cf_slope_amps_per_us: float
    cf_bus_volts: int
    prospective_amps: float
    peak_amps: float
    peak_seconds: float
    bus_empty_seconds: float
    stored_joules: float
    neighbour_racks: int
    samples: list[FaultSample]
    devices: list[FaultDevice]
    row_devices: list[FaultRowDevice]
    selectivity: list[FaultSelectivity]
    outcomes: list[FaultOutcome]
    selected: FaultOutcome
    constants: list[FaultConstant]
    intro_title: str
    intro: str
    caption_current: str
    caption_voltage: str
    selectivity_note: str
    provenance: list[FaultProvenance]
    limits: list[str]


# --- The breaker's race (DCI-258, app/breaker_race.py) ----------------------


class RaceInput(CamelModel):
    """One input of the race, tagged with what it rests on."""

    id: str
    label: str
    value: float
    unit: str
    # "source": a published figure. "derived": computed from this twin's own
    # engine. "estimate": this twin's, with nothing published behind it.
    tag: Literal["source", "derived", "estimate"]
    note: str


class RaceSample(CamelModel):
    t: float
    amps: float
    cap_volts: float


class RaceOpening(CamelModel):
    """A trip-and-delay breaker at the instant it interrupts."""

    delay_us: float
    trip_us: float
    open_us: float
    open_amps: float
    # I_trip + (V/L) x delay: the straight-line estimate.
    linear_amps: float
    inductor_joules: float
    cap_released_joules: float
    resistor_joules: float
    cap_volts: float
    let_through: float


class RaceSlow(CamelModel):
    """A mechanical breaker that opens after the capacitors have emptied."""

    open_ms: float
    peak_amps: float
    cap_let_through: float
    rectifier_let_through: float
    energy_joules: float


class RaceCell(CamelModel):
    """One choice of bus capacitance and loop inductance."""

    cap_mf: float
    loop_uh: float
    regime: Literal["underdamped", "critical", "overdamped"]
    slope_amps_per_us: float
    z_ohms: float
    damping: float
    peak_amps: float
    peak_us: float
    stored_joules: float
    samples: list[RaceSample]
    sscb: list[RaceOpening]
    mccb: RaceSlow


class RaceSpread(CamelModel):
    """How far the opening current moves when only the capacitance changes."""

    loop_uh: float
    delay_us: float
    least_amps: float
    most_amps: float
    spread_percent: float
    # The unprotected peak over the same capacitances, for contrast.
    least_peak_amps: float
    most_peak_amps: float


class RaceLowVoltage(CamelModel):
    """The same capacitors and loop on the 54 V bus."""

    volts: int
    rated_amps: float
    trip_amps: float
    peak_amps: float
    peak_us: float
    stored_joules: float
    peak_share_of_rated: float
    energy_share: float
    reaches_trip: bool


class RaceStep(CamelModel):
    t: float
    amps: float
    cap_volts: float
    energy_to_fault_joules: float
    inductor_joules: float


class RaceRun(CamelModel):
    """One preset, or the caller's own circuit and breaker, played through."""

    id: str
    label: str
    volts: float
    cap_mf: float
    loop_uh: float
    ohms: float
    breaker: Literal["sscb", "mccb"]
    trip_amps: float
    delay_us: float
    peak_amps: float
    peak_us: float
    # None when the current never reaches the trip threshold.
    open_us: float | None
    open_amps: float | None
    inductor_joules_at_open: float | None
    let_through: float
    energy_to_fault_joules: float
    steps: list[RaceStep]
    summary: str


class RaceOtherCircuit(CamelModel):
    """The DC fault page's own circuit through the same breaker."""

    cap_mf: float
    loop_uh: float
    ohms: float
    peak_amps: float
    peak_us: float
    opening: RaceOpening


class BreakerRaceResponse(CamelModel):
    """``GET /api/faultrace``."""

    title: str
    intro: str
    bus_volts: int
    rated_amps: float
    trip_amps: float
    cap_choices_mf: list[float]
    loop_choices_uh: list[float]
    delay_choices_us: list[float]
    default_cap_mf: float
    default_loop_uh: float
    default_delay_us: float
    mccb_open_ms: float
    cells: list[RaceCell]
    spreads: list[RaceSpread]
    low_voltage: RaceLowVoltage
    low_voltage_note: str
    page_circuit: RaceOtherCircuit
    page_circuit_note: str
    presets: list[str]
    run: RaceRun
    inputs: list[RaceInput]
    caption: str
    lesson: str
    provenance: list[FaultProvenance]
    limits: list[str]
