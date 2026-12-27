"""Data models for the PowerEdge T360 digital twin.

Same conventions as the other twins: snake_case in Python, camelCase over the
wire. The subject is one decision about a one-socket tower in a small office:
what goes in it, and therefore which room it may stand in. Every figure in the
trace is Dell's or arithmetic on Dell's, and each step names the tables it
reads; the trace carries no estimated wattage.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "room",        # the office air the tower breathes in and out
    "outlet",      # one 120 V wall socket
    "storage",     # the front drive bay
    "cooling",     # the system fan, and the card fan with its shroud
    "cpu",         # the one processor under its heat sink
    "memory",      # four DDR5 UDIMM slots
    "power",       # one or two power supplies
    "management",  # iDRAC9
    "network",     # the two 1 GbE ports on the board
    "expansion",   # four PCIe slots
]

#: Everything that is part of the server; the other two kinds are the building.
CHASSIS_KINDS = frozenset(
    {"storage", "cooling", "cpu", "memory", "power", "management", "network", "expansion"}
)

Phase = Literal[
    "unbox",     # delivered, on a desk, unplugged
    "quiet",     # the quietest build, running
    "volume",    # more memory, two drives, two hot-swap supplies
    "storage",   # 95 W processor, 32 GB modules, eight drives, no GPU
    "card",      # an NVIDIA A2 goes into slot 2
    "cap",       # the card's performance is capped
    "supply",    # the 700 W supply is refused at a 120 V socket
    "decide",    # what the office keeps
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
    """The tower's side view, annotated. ``width``/``height`` set the viewBox."""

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


class TowerState(CamelModel):
    """One moment of the decision; pure data the renderer consumes."""

    step: int
    phase: Phase
    label: str
    description: str
    active_regions: list[str]

    # The build in the case at this step (an id in ``builds``).
    build_id: str = camel("buildId")
    build_name: str = camel("buildName")

    # The hero counter: how many of Dell's five acoustical categories this
    # build can no longer live in. category - 1, and 0 while nothing runs.
    rooms_ruled_out: int = camel("roomsRuledOut", ge=0, le=5)
    ruled_out_rooms: list[str] = camel("ruledOutRooms", default_factory=list)
    acoustic_category: int = camel("acousticCategory", ge=0, le=6)

    # Dell's declared mean sound power, bels, and sound pressure at the
    # bystander position, dB(A). None while the fans are not running.
    idle_bels: float | None = camel("idleBels", default=None)
    operating_bels: float | None = camel("operatingBels", default=None)
    operating_dba: int | None = camel("operatingDba", default=None)

    # The socket, in amperes. supply_max_amps is Dell's maximum input current
    # for the supply fitted (the pair is 1+1, so one supply's figure); the
    # 12 A limit is 80% of a 15 A breaker, North American practice.
    supply: str
    supply_count: int = camel("supplyCount", ge=1, le=2)
    wall_volts: int = camel("wallVolts", ge=0)
    supply_max_amps: float = camel("supplyMaxAmps", ge=0)
    socket_headroom_amps: float = camel("socketHeadroomAmps")
    socket_limit_amps: float = camel("socketLimitAmps", default=12.0)

    card_watts: int = camel("cardWatts", ge=0)
    card_fan_fitted: bool = camel("cardFanFitted")
    power_capped: bool = camel("powerCapped")
    # A request the tables refuse; empty where nothing was refused.
    refused: str = ""
    # The tables of Dell's guide this step's figures are read from.
    tables: list[str]
    cycle_cost: int = camel("cycleCost", default=1)


class CategoryLimit(CamelModel):
    category: int
    name: str
    idle_max_bels: float
    operating_max_bels: float
    meaning: str


class ModeMarginRow(CamelModel):
    """One mode's distance, in bels, to the category lines around a build."""

    under_ceiling: float = camel("underCeiling")
    over_quieter: float | None = camel("overQuieter", default=None)


class BuildRow(CamelModel):
    """One build of Dell's acoustical tables, judged against the limits."""

    id: str
    name: str
    processor: str
    memory: str
    drives: str
    supply: str
    cards: str
    idle_bels: float
    operating_bels: float
    idle_dba: int | None = None
    operating_dba: int | None = None
    hot_max_bels: float | None = None
    category: int
    rooms_ruled_out: int = camel("roomsRuledOut")
    basis: str
    # How close the declared means sit to a line, and what the K v Dell
    # prints beside them does. K v only adds: mean + K v is the statistical
    # upper limit, so no field here reads a unit as quieter than declared.
    idle_margin: ModeMarginRow = camel("idleMargin")
    operating_margin: ModeMarginRow = camel("operatingMargin")
    near: bool
    idle_kv_bels: float | None = camel("idleKvBels", default=None)
    operating_kv_bels: float | None = camel("operatingKvBels", default=None)
    kv_basis: str = camel("kvBasis")
    upper_category: int | None = camel("upperCategory", default=None)
    margin_note: str = camel("marginNote")


class SupplyRow(CamelModel):
    name: str
    efficiency: str
    mount: str
    high_line_watts: int
    low_line_watts: int | None = None
    max_input_amps: float | None = None
    office_outlet: bool
    reason: str


class TowerResponse(CamelModel):
    trace: list[TowerState]
    intro_title: str = ""
    intro: str = ""
    categories: list[CategoryLimit] = Field(default_factory=list)
    builds: list[BuildRow] = Field(default_factory=list)
    supplies: list[SupplyRow] = Field(default_factory=list)
    # Where the sources disagree with each other or leave something unsaid.
    conflicts: list[str] = Field(default_factory=list)
    margin_caption: str = camel("marginCaption", default="")
    viz: Viz | None = None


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
