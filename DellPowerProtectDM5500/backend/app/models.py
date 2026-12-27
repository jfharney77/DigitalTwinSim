"""Data models for the PowerProtect DM5500 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly.

The subject is one 2U appliance that holds PowerProtect Data Manager and the
storage its backups land on. The trace carries three capacities on every
step: terabytes of drives fitted, terabytes Dell allows for that hardware,
and terabytes licensed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "control",    # the Data Manager software
    "license",    # the licence: how much of the allowance may be used
    "cloud",      # the Cloud Tier, outside the box
    "boot",       # the two boot SSDs
    "cache",      # a metadata cache SSD slot
    "hostdrive",  # the two internal hard drives, never sold as capacity
    "drive",      # hard drives that hold backups
    "array",      # an expansion enclosure
]

CapacityPhase = Literal[
    "racked",       # 13 drives in 24 slots, dark
    "stack",        # the software starts; the default 12 TB licence
    "licensed",     # a permanent 24 TB licence
    "fill",         # backups fill the 24 TB
    "cache",        # the 3.84 TB cache SSD goes into slot 3
    "drives",       # ten more hard drives
    "ladder",       # the licence climbs from 24 to 96 TB
    "enclosure-1",  # to 144 TB
    "enclosure-2",  # to 192 TB
    "enclosure-3",  # to 256 TB, and the uneven last step
    "steady",       # full: nothing left to add to the box
]

# What is in one of the 24 server slots.
SlotFill = Literal["filler", "boot", "cache", "internal", "customer"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ApplianceRegion(CamelModel):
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


class OpenQuestion(CamelModel):
    """Something Dell's pages disagree on, or do not say."""

    title: str
    detail: str


class ApplianceAnatomy(CamelModel):
    """The appliance, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ApplianceRegion]
    stats: list[Stat]
    open_questions: list[OpenQuestion] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class CapacityState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: CapacityPhase
    label: str
    description: str
    active_regions: list[str]
    software_up: bool = False
    # The 24 slots in number order, and what is behind them.
    slots: list[SlotFill]
    customer_drives: int = Field(ge=0, le=18)
    slot_three_filled: bool = False
    enclosures: int = Field(ge=0, le=3)
    # Customer drives in the server that add nothing to the allowance.
    idle_drives: int = Field(ge=0)
    # The three capacities, and the backups stored (illustrative).
    raw_tb: int = Field(ge=0)
    allowed_tb: int = Field(ge=0, le=256)
    licensed_tb: int = Field(ge=0, le=256)
    stored_tb: int = Field(ge=0)
    # The most the Cloud Tier can hold at this licence (Dell: 2:1).
    cloud_tier_tb: int = Field(ge=0)
    cache_tb: float = Field(ge=0)
    # Gigabytes of cache for each terabyte allowed.
    cache_gb_per_tb: float = Field(ge=0)
    # Licence steps bought at this step, and the size of the last one.
    steps_bought: list[int] = Field(default_factory=list)
    last_step_tb: int = Field(ge=0)
    # The two counters that exist to be 0.
    licensed_above_fitted_tb: int = Field(ge=0)
    capacity_above_cache_tb: int = Field(ge=0)
    # Illustrative days since the appliance was racked.
    elapsed_days: int
    cycle_cost: int = 1


class Rung(CamelModel):
    """One licence Dell sells and the least hardware that allows it."""

    tb: int
    step_tb: int
    customer_drives: int
    slot_three: bool
    enclosures: int
    raw_tb: int
    cache_gb_per_tb: float


class BuildRow(CamelModel):
    """One hardware build and the most it allows."""

    id: str
    name: str
    drives: str
    raw_tb: int
    allowed_tb: int
    # What this build adds to the allowance of the one before it.
    added_tb: int
    usable_over_raw: float
    cache_tb: float
    cache_gb_per_tb: float
    source: str


class Arithmetic(CamelModel):
    """The tables the trace is computed from, served so the page can show
    them rather than assert them."""

    ladder: list[Rung]
    builds: list[BuildRow]
    cache_rule_tb: int
    licence_step_tb: int
    max_licence_tb: int
    default_licence_tb: int
    default_licence_days: int
    cloud_per_active: int
    ui_installed_two_enclosures_tb: int
    note: str


class ScenarioInfo(CamelModel):
    """Another order of work ``/api/capacity?scenario=<id>`` plays. The
    numbers are read off its own run."""

    id: str
    title: str
    summary: str
    idle_drives: int
    raw_tb: int
    allowed_tb: int


class CapacityResponse(CamelModel):
    trace: list[CapacityState]
    viz: Viz | None = None
    arithmetic: Arithmetic
    scenario: str | None = None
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
