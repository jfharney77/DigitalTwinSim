"""Data models for the Dell Chromebook 14 twin. snake_case in Python, camelCase
over the wire; ``frontend/src/types.ts`` matches by hand."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "soc", "memory", "storage", "wireless", "io", "power", "battery",
    "display", "outlet", "chassis",
]

DayPhase = Literal["browse", "call", "read", "sleep", "charge", "full"]

ChargeMode = Literal["standard", "express", "boost"]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class BoardRegion(CamelModel):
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


class LaptopAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class DaySegment(CamelModel):
    """A stretch of the school day. ``estimated`` is true for every watt
    here: Dell publishes none."""

    id: str
    label: str
    hours: float = Field(ge=0, le=24)
    watts: float = Field(ge=0)
    estimated: bool = True


class Cart(CamelModel):
    units: int = Field(30, ge=1, le=60)
    volts: float = 120
    breaker_a: float = 15
    # The share of the breaker's rating the cart may draw (the 80 % figure).
    continuous_fraction: float = 0.8
    mode: ChargeMode = "express"
    # None: every unit charges at once.
    bank_size: int | None = None


class ClassroomState(CamelModel):
    """One 15-minute step. Through the day the pack figures are one
    laptop's; in the cart they are a laptop in the bank that is charging.
    ``pack_pct`` is a share of what the pack holds when full at its health.
    Watts are averages over the step except ``cart_peak_w``, the highest
    minute in it."""

    step: int
    phase: DayPhase
    segment: str
    label: str
    description: str
    active_regions: list[str]
    t_h: float
    plugged: bool
    system_watts: float
    drawn_wh: float
    pack_wh: float
    pack_pct: float
    usable_wh: float
    # The cart. All zero until the laptops are plugged in.
    bank: int
    banks: int
    units_charging: int
    units_full: int
    unit_pack_w: float
    pack_in_w: float
    cart_wall_w: float
    cart_peak_w: float
    cart_peak_amps: float
    cart_limit_w: float
    breaker_w: float
    adapter_loss_w: float
    charge_loss_w: float
    over_limit: bool
    over_breaker: bool
    boosting: bool
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    cycle_cost: int = 1


class Scenario(CamelModel):
    id: str
    name: str
    summary: str
    health_pct: float
    cart: Cart
    day: list[DaySegment]


class DaySummary(CamelModel):
    """What the trace adds up to, for the page's headline."""

    day_wh: float
    left_wh: float
    left_pct: float
    cart_peak_w: float
    cart_peak_amps: float
    cart_limit_w: float
    breaker_w: float
    minutes_over_limit: int
    minutes_to_full: int
    wall_wh: float
    stored_wh: float


class DayResponse(CamelModel):
    trace: list[ClassroomState]
    viz: Viz | None = None
    scenario: str
    battery_wh: float
    health_pct: float
    cart: Cart
    summary: DaySummary
    intro_title: str = ""
    intro: str = ""
    estimate_note: str = ""


class HealthRow(CamelModel):
    health_pct: float
    usable_wh: float
    left_wh: float
    left_pct: float


class ModeRow(CamelModel):
    mode: ChargeMode
    name: str
    basis: str
    # Dell's figure for the mode, where there is one.
    dell_point: str | None = None
    pack_w: float
    wall_w: float
    adapter_out_w: float
    cart_w: float
    cart_amps: float
    units_under_limit: int
    units_under_breaker: int
    fits: bool


class Finding(CamelModel):
    id: str
    title: str
    text: str


class CartResponse(CamelModel):
    """The two tables, and every input the page's calculator needs."""

    battery_wh: float
    adapter_w: float
    charge_efficiency: float
    adapter_efficiency: float
    taper_from: float
    taper_floor: float
    boost_until: float
    units: int
    volts: float
    breaker_a: float
    continuous_fraction: float
    limit_w: float
    breaker_w: float
    day: list[DaySegment]
    day_wh: float
    health: list[HealthRow]
    modes: list[ModeRow]
    findings: list[Finding]
    estimate_note: str
    not_published: list[str]
    conflicts: list[str]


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
