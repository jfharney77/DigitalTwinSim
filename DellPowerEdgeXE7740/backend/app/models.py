"""Data models for the PowerEdge XE7740 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend consumes responses directly.

The subject is one air-cooled 4U server that takes PCIe accelerator cards. Its
sixteen GPU slots hold either eight double-wide cards of up to 600 W or
sixteen single-wide cards of up to 75 W, and the trace is a power-budget walk
through both populations. Every watt in a ``PowerOnState`` is a figure from
Dell's Installation and Service Manual or arithmetic on those figures; the
terms Dell does not publish are left out of the ledger, not estimated.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # one GPU slot, or the double-wide card covering two of them
    "compute",     # the two Xeon 6 processors
    "memory",      # the two banks of sixteen DDR5 RDIMM slots
    "network",     # the eight rear PCIe slots and the OCP 3.0 slot
    "storage",     # the E3.S NVMe bay and the BOSS-N1 boot module
    "cooling",     # twelve front GPU fans and four mid-tray dual-fan modules
    "power",       # eight power supplies in two zones
    "management",  # the DC-SCM board that carries iDRAC10
]

#: Which card population the GPU cage is built for.
PopulationId = Literal["dw", "sw"]

# The budget walk, in order. The second half repeats the first with the other
# population, so its phases carry their own names: a trace never runs
# backwards through its phase list.
PowerOnPhase = Literal[
    "empty",     # racked, GPU cage empty, eight supplies fitted
    "populate",  # eight double-wide cards go in
    "poweron",   # both power zones come up at 230 V
    "load",      # every card at its cap, every watt leaving in air
    "derate",    # the line drops to 208 V: 300 W less from each supply
    "psufail",   # one GPU-zone supply fails
    "swap",      # eight cards out, sixteen single-wide cards in
    "reload",    # the same box at 230 V and full load
    "rederate",  # the same drop to 208 V
    "refail",    # the same supply fails
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ServerRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None
    # The processor (0 or 1) a slot, or the processor itself, is attached to.
    processor: Literal[0, 1] | None = None
    # The grid a power supply is fed from. ILLUSTRATIVE: Dell gives three and
    # three in the GPU zone, not the bays.
    grid: Literal["A", "B"] | None = None


class JobPlacement(CamelModel):
    """A job of ``cards`` cards: where it goes in a full cage, and where
    Dell's install order would put that many cards in a part-filled one."""

    cards: int
    slots: list[int]
    same_pairs: int
    cross_pairs: int
    dell_slots: list[int]
    dell_same_pairs: int
    dell_cross_pairs: int


class PopulationWiring(CamelModel):
    population: PopulationId
    same_pairs: int
    cross_pairs: int
    jobs: list[JobPlacement]


class Wiring(CamelModel):
    caption: str
    unknown: str
    populations: list[PopulationWiring]


class ZoneBox(CamelModel):
    """An outline around one of the chassis's two power zones on the map."""

    id: str
    label: str
    x: float
    y: float
    w: float
    h: float


class Population(CamelModel):
    """One way of filling the GPU cage, as data. ``regions`` replaces every
    region of kind ``gpu`` on the map; nothing else on the map changes."""

    id: PopulationId
    name: str
    card_count: int
    # Slot positions one card covers: 2 for double-wide, 1 for single-wide.
    slots_per_card: int
    # Dell's per-card power limit for this slot arrangement, in watts.
    card_cap_watts: int
    # The card the trace fits, as Dell's manual names it.
    example_card: str
    # Dell's maximum inlet-air temperature with the cage full of that card.
    max_inlet_c: int
    regions: list[ServerRegion]


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ServerAnatomy(CamelModel):
    """The chassis map, annotated. ``width``/``height`` set the viewBox.

    ``regions`` is the map with the default (double-wide) population in the
    cage. ``populations`` holds the cage for each population; the frontend
    swaps the ``gpu`` regions for the population a trace step names."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    zones: list[ZoneBox] = Field(default_factory=list)
    populations: list[Population] = Field(default_factory=list)
    wiring: Wiring | None = None
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the budget walk; pure data the renderer consumes.

    All watts are budgets at nameplate, not measurements."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids lit at this step. They resolve on the map of ``population``.
    active_regions: list[str]
    # Supplies that have failed at this step (region ids), drawn as failed.
    failed_regions: list[str] = Field(default_factory=list)
    # UI dwell ticks; the card swap is the long step.
    cycle_cost: int = 1

    # --- what is in the cage ---
    population: PopulationId
    cards: int = Field(ge=0, le=16)
    card_cap_watts: int
    # Slot positions the cards cover, of sixteen.
    slots_covered: int = Field(ge=0, le=16)
    # Dell's inlet-air limit for what is fitted, in degrees Celsius.
    max_inlet_c: int

    # --- the supply side ---
    powered: bool
    line_volts: int
    # What one supply delivers at this line voltage (Dell's rating).
    psu_watts: int
    # Rated watts each supply has lost to the line voltage (0 or 300).
    derating_per_psu_watts: int
    psus_live: int = Field(ge=0, le=8)
    installed_capacity_watts: int
    # psus_live x derating_per_psu_watts: capacity gone with no failure.
    capacity_lost_to_line_watts: int

    # --- the GPU zone ledger (supplies 3 to 8) ---
    accel_watts: int
    gpu_fan_watts: int
    baseboard_watts: int
    nic_watts: int
    gpu_zone_load_watts: int
    gpu_zone_psus_live: int = Field(ge=0, le=6)
    gpu_zone_capacity_watts: int
    # What each grid's live GPU-zone supplies are rated to deliver, so what is
    # left when the other grid is lost (DCI-241). Like every figure here it is
    # a rating: it does not go to zero while the server is off.
    gpu_zone_grid_a_watts: int = Field(ge=0)
    gpu_zone_grid_b_watts: int = Field(ge=0)
    # What the zone still has if either grid is lost: the smaller grid.
    gpu_zone_guaranteed_watts: int
    # guaranteed minus load. Negative: losing a grid now would leave the
    # zone short of its budget.
    gpu_zone_headroom_watts: int
    grid_redundant: bool
    # The fewest GPU-zone supplies that carry the zone's budget at this line.
    gpu_zone_psus_needed: int
    # The same ledger with the fans estimated by the cube law at this step's
    # inlet limit (DCI-244, app/airflow.py). An estimate beside Dell's one fan
    # figure, never a replacement for it.
    gpu_fan_watts_estimate: int | None = None
    gpu_zone_load_estimate_watts: int | None = None
    gpu_zone_headroom_estimate_watts: int | None = None

    # --- the CPU zone (supplies 1 and 2): only the published term ---
    cpu_watts: int
    cpu_zone_guaranteed_watts: int


class FanModel(CamelModel):
    """The fan what-if panel (DCI-244): constants, caps and leveled prose."""

    full_fan_watts: int
    other_watts: int
    cal_watts: int
    cal_inlet_c: int
    air_limit_c: int
    min_airflow: float
    guaranteed_watts: int
    wide_cards: int
    wide_cap_watts: int
    narrow_cards: int
    narrow_cap_watts: int
    # The largest whole-watt cap per double-wide card that fits one grid, one
    # entry per degree of inlet from caps_from_inlet_c up.
    caps_from_inlet_c: int
    caps: list[int]
    intro: str
    reading: str
    caveat: str


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing prose, leveled like every other block of text in the app
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    fan_model: FanModel | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Server regions this category slots into (ids from anatomy.py).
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
