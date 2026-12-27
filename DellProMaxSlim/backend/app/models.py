"""Data models for the Dell Pro Max Slim digital twin.

snake_case in Python, camelCase over the wire. The subject is a
small-form-factor workstation whose binding limits are not the supply's total:
the slot picks the card, the cooler picks the sustained watts, and one 18 A
rail may cap the burst. ``unsupportedConfigurations`` exists to be zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "wall",      # the AC inlet
    "supply",    # the 360 W power supply unit
    "rail",      # one of its three 12 V rails
    "cpu",       # the Intel Core Ultra 200S processor
    "gpu",       # the half-height graphics card
    "slot",      # an expansion slot
    "memory",    # DDR5 modules
    "storage",   # M.2 NVMe drives
    "board",     # motherboard, drives, ports: "the rest"
    "cooling",   # a CPU cooler or the system fan
    "chassis",   # the box itself, drawn end on: 95 mm wide
]

# The T2 twin's phases; here the peak tests three ceilings and not one budget.
BudgetPhase = Literal[
    "off", "power", "post", "boot", "idle", "prepare", "ramp", "peak", "sustained", "done",
]

#: Which ceiling holds the processor. "none" means the work asks for less.
CpuBinding = Literal["none", "turbo", "rail", "total", "cooler", "base"]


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
    active_regions: list[str]
    # The three terms of the DC sum, in watts.
    cpu_watts: float
    gpu_watts: float
    rest_watts: float
    dc_watts: float
    psu_rating_watts: int
    headroom_watts: float
    over_budget_watts: float = Field(ge=0, le=0)
    load_percent: int
    efficiency_percent: float
    wall_watts: int
    loss_watts: float
    # The ceiling that holds the processor on this step.
    cpu_binding: CpuBinding
    # Processor current on 12VA and, when both CPU connectors are split, 12VB.
    primary_rail_amps: float
    second_rail_amps: float
    # 75 W minus the card's draw.
    slot_headroom_watts: float
    # Offered builds whose card the slot cannot power. Exists to be zero.
    unsupported_configurations: int = Field(ge=0)
    elapsed_seconds: int
    cycle_cost: int = 1


class BuildRow(CamelModel):
    """One processor, cooler and card: what the arithmetic says and what it
    cannot say without an answer Dell has not published."""

    cpu_id: str
    cpu_name: str
    base_watts: int
    turbo_watts: int | None
    cooler_watts: int
    gpu_id: str
    gpu_name: str
    gpu_watts: int
    peak_dc_watts: int | None     # turbo + card + rest, nothing capped
    sustained_cpu_watts: int
    fits_slot: bool
    open_reasons: list[str]       # empty when nothing is open
    fitted: bool = False


class BuildSummary(CamelModel):
    offered: int
    unsupported: int
    open: int


class AllowanceRow(CamelModel):
    """The fitted build's processor watts at one "everything else" figure."""

    rest_watts: float
    cpu_watts: float
    cpu_binding: CpuBinding
    assumed: bool = False   # the figure the trace uses


class CardCeiling(CamelModel):
    gpu_id: str
    gpu_name: str
    gpu_watts: int
    cpu_watts: float


class RegionOverride(CamelModel):
    """What a block on the map reads when another supply is fitted."""

    id: str
    label: str
    description: str


class SupplyUnit(CamelModel):
    """The supply under study when it is not the drawn build's 360 W unit."""

    id: str
    name: str
    rating_watts: int
    rails: dict[str, int]
    note: str
    allowance: list[AllowanceRow]
    cards: list[CardCeiling]
    regions: list[RegionOverride]


class BudgetResponse(CamelModel):
    trace: list[BudgetState]
    viz: Viz | None = None
    # The two settings this trace was run under.
    cooler: str = "125"
    rail: str = "one-rail"
    matrix: list[BuildRow] = Field(default_factory=list)
    summary: BuildSummary | None = None
    intro_title: str = ""
    intro: str = ""
    supply_unit: SupplyUnit | None = None

    @model_serializer(mode="wrap")
    def _omit_default_supply(self, handler):
        # The 360 W answer carries no trace of the supply setting at all.
        data = handler(self)
        if self.supply_unit is None:
            data.pop("supplyUnit", None)
            data.pop("supply_unit", None)
        return data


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
