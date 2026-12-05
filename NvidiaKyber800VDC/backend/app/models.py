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
