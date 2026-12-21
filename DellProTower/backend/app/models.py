"""Data models for the Dell Pro Tower digital twin.

snake_case in Python, camelCase over the wire. The subject is a business
tower sold with one of two internal supplies. An order is a processor, a
graphics card and a supply; the trace adds the order up, lets the supply
accept or refuse it, and then shows how much of the wall's power stays in the
supply as heat. ``overBudgetWatts`` exists to be zero.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "wall",      # the AC inlet
    "supply",    # the internal power supply, 180 W or 360 W
    "cpu",       # the 65 W processor
    "gpu",       # the graphics card
    "slot",      # an expansion slot
    "memory",    # DDR5 modules
    "storage",   # the M.2 drive and the two bays
    "board",     # system board, ports: "the rest"
    "cooling",   # the processor cooler or the chassis fan
    "chassis",   # the box itself, seen from the front
]

BuildPhase = Literal["pick", "supply", "refused", "post", "idle", "office", "full"]

#: Where a wattage came from. ``dell``: a Dell page or brochure. ``maker``:
#: the part maker's own page. ``estimate``: this twin's figure.
SourceTag = Literal["dell", "maker", "estimate"]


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
    flow_paths: list[FlowPath] = Field(default_factory=list)


class BuildState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: BuildPhase
    label: str
    description: str
    active_regions: list[str]
    # The DC ledger, in watts: the five rows sum to dc_watts on every step.
    cpu_watts: float
    card_watts: float
    board_watts: float
    memory_watts: float
    drive_watts: float
    # board + memory + drive, for the map's one "everything else" line.
    rest_watts: float
    dc_watts: float
    # The order at full load, the same on every step: what the supply is
    # asked to be able to carry.
    planned_dc_watts: float
    psu_rating_watts: int
    headroom_watts: float
    # DC load past the rating. Exists to be zero: a refused order draws nothing.
    over_budget_watts: float = Field(ge=0, le=0)
    load_percent: float
    efficiency_percent: float
    wall_watts: float
    supply_heat_watts: float
    # The same DC load on the supply that was not ordered; None when that
    # supply could not carry it.
    other_wall_watts: float | None
    other_supply_heat_watts: float | None
    elapsed_seconds: int
    cycle_cost: int = 1


class LedgerPart(CamelModel):
    """One row of the order at full load, with where its figure came from."""

    id: str
    name: str
    watts: float
    source: SourceTag
    note: str


class Verdict(CamelModel):
    """What the ordered supply says to the order."""

    fits: bool
    reason: str
    planned_dc_watts: float
    psu_rating_watts: int
    # Rating less the processor and the rest: what the supply leaves a card.
    card_allowance_watts: float
    # planned minus rating when refused, else 0.
    short_by_watts: float


class FitRow(CamelModel):
    """One card with the chosen processor, on both supplies, at full load."""

    card_id: str
    card_name: str
    card_watts: float
    source: SourceTag
    # Where Dell lists the card, in a few words.
    listing: str
    needs_cable: bool
    planned_dc_watts: float
    fits_small: bool
    fits_large: bool
    # Wall and supply-heat watts at full load; None where the order is refused.
    wall_small_watts: float | None
    heat_small_watts: float | None
    wall_large_watts: float | None
    heat_large_watts: float | None
    ordered: bool = False


class CurvePoint(CamelModel):
    """Both supplies at one DC load."""

    dc_watts: float
    small_efficiency_percent: float | None
    large_efficiency_percent: float
    small_heat_watts: float | None
    large_heat_watts: float
    # Below 20 % of the rating nothing is certified; the figure is an estimate.
    small_estimated: bool
    large_estimated: bool


class RegionOverride(CamelModel):
    """What a block on the map reads for this order."""

    id: str
    label: str
    description: str
    w: float | None = None


class OrderEcho(CamelModel):
    cpu: str
    card: str
    supply: str
    cpu_name: str
    card_name: str
    supply_name: str
    other_supply_name: str


class BuildResponse(CamelModel):
    trace: list[BuildState]
    viz: Viz | None = None
    order: OrderEcho | None = None
    verdict: Verdict | None = None
    parts: list[LedgerPart] = Field(default_factory=list)
    matrix: list[FitRow] = Field(default_factory=list)
    curve: list[CurvePoint] = Field(default_factory=list)
    regions: list[RegionOverride] = Field(default_factory=list)
    intro_title: str = ""
    intro: str = ""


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
