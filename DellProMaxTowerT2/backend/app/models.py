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
