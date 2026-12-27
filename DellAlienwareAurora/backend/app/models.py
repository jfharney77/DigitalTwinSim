"""Data models for the Alienware Aurora (ACT1250) desktop digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly. No field embeds a digit or an acronym, so ``to_camel`` guesses
every wire key right (``tools/check_wire_keys.py`` checks).

The subject is a mid-size gaming desktop and the one idea is its power
budget. A supply's rating is a budget, and on every step of the trace

    processor rail + graphics card + everything else + headroom = 500 W

closes exactly, in whole watts. ``over_budget_watts`` exists to be zero on
the build Dell ships.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "vent",     # an opening for air: the front intake, the side array, the top
    "vrm",      # the board's voltage regulators for the processor
    "cpu",      # the processor
    "cooling",  # the processor's cooler
    "memory",   # the DDR5 modules
    "board",    # motherboard, chipset, slots
    "gpu",      # the graphics card
    "storage",  # the M.2 solid-state drive
    "supply",   # the power supply unit
    "wall",     # the power cord and the outlet
]

BudgetPhase = Literal[
    "off",          # switched off at the supply: nothing drawn
    "standby",      # plugged in and off: the standby rail only
    "post",         # firmware self-test
    "desktop",      # Windows idle
    "game-load",    # a game running: the card at its limit, the processor not
    "cpu-burst",    # a level loads: the processor at its limit, the card waiting
    "both-limits",  # processor and card at their published limits together
    "done",         # back to the desktop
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
    """The tower drawn as a power map, front at x = 0. ``width``/``height`` set the viewBox."""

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


class BudgetState(CamelModel):
    """One step of the trace; pure data the renderer consumes. Every watt
    figure on the supply's output is a whole number, so the budget closes
    exactly."""

    step: int
    phase: BudgetPhase
    label: str
    description: str
    active_regions: list[str]
    # The supply's rating (Dell's figure), repeated on every step so the
    # budget ledger can be held to it.
    psu_rated_watts: int
    # The processor's package power, what its regulators lose making it, and
    # their sum: what the processor costs the supply's 12 V output.
    cpu_package_watts: int
    vrm_loss_watts: int
    cpu_rail_watts: int
    gpu_watts: int
    rest_watts: int
    # cpu_rail + gpu + rest, and what is left of the rating.
    dc_load_watts: int
    headroom_watts: int
    # Load above the rating. Exists to be zero on the build Dell ships.
    over_budget_watts: int = Field(ge=0, le=0)
    load_percent: float
    # The 80 PLUS Platinum minimum at this load, and what follows from it.
    efficiency_percent: float
    wall_watts: float
    supply_heat_watts: float
    # Builds on Dell's page whose supply the page does not list. A constant:
    # they are counted, not modelled.
    builds_without_a_listed_supply: int
    elapsed_seconds: int
    cycle_cost: int = 1


class BuildRow(CamelModel):
    """One processor and card pairing Dell lists, at both published limits."""

    id: str
    name: str
    processor: str
    card: str
    # How many of the page's listed builds use this pairing.
    listed_builds: int
    cpu_max_watts: int
    card_watts: int
    nvidia_required_watts: int
    cpu_rail_watts: int
    rest_watts: int
    dc_load_watts: int
    # Dell's supply for this pairing, or None where the page lists none.
    listed_supply_watts: int | None
    # Against the 500 W supply, the only one the page lists.
    percent_of_supply: float
    headroom_on_supply_watts: int
    fits_supply: bool
    # What NVIDIA's figure keeps beyond this load.
    nvidia_margin_watts: int
    note: str
    # True for the build the trace plays.
    built: bool = False


class CurvePoint(CamelModel):
    load_percent: float
    efficiency_percent: float
    # True at 20, 50 and 100 %, where 80 PLUS certifies a minimum.
    certified: bool


class SensitivityCell(CamelModel):
    """The both-limits budget with the two estimates moved."""

    vrm_efficiency_percent: int
    rest_watts: int
    dc_load_watts: int
    headroom_watts: int


class BudgetResponse(CamelModel):
    trace: list[BudgetState]
    viz: Viz | None = None
    builds: list[BuildRow] = Field(default_factory=list)
    curve: list[CurvePoint] = Field(default_factory=list)
    sensitivity: list[SensitivityCell] = Field(default_factory=list)
    intro_title: str = ""
    intro: str = ""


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
