"""Data models for the Dell PowerEdge R660xs digital twin.

The subject is a 1U two-socket Xeon server sold on price whose manual rates
some builds for ASHRAE A3 and A4. The one idea is that **altitude erases the
class**: each class is derated with its own slope, the steeper A3 and A4
lines meet A2's near 3,000 m, and at the top of the server's range the
extended rating is worth nothing. The trace is one build carried up a
mountain, one altitude per step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # an EPYC 9004 socket
    "dimm",        # one processor's twelve DIMM slots
    "cooling",     # the fan wall
    "storage",     # the front drive cage
    "rear",        # the rear drive module
    "riser",       # a riser position (1 to 4)
    "network",     # the OCP NIC 3.0 slot
    "management",  # iDRAC
    "power",       # the supplies
]

ClimbPhase = Literal[
    "build",      # the configuration and TDP, and the classes Dell allows it
    "sea-level",  # the three class lines and the build's ceiling at 0 m
    "climb",      # one altitude up the range
    "crossing",   # two class lines meet
    "top",        # 3,048 m, the top of the server's range
]


class Photo(CamelModel):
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


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ServerAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class Finding(CamelModel):
    """One Dell rule as it applies to this build."""

    rule: str
    verdict: Literal["allows", "blocks", "refuses", "note"]
    text: str
    source: str   # the table or section
    quote: str    # Dell's words
    url: str
    verified: bool  # False: quoted from the spec, not re-read (shown as "reading")


class Counter(CamelModel):
    label: str
    value: str
    hero: bool = False


class Build(CamelModel):
    """The build, and what Dell's tables say about it at its site."""

    config: str
    config_label: str
    tdp_watts: int
    altitude_m: int
    table_max_c: int | None
    fan: str
    classes_allowed: list[str]
    ceiling_c: float | None
    ceiling_class: str
    headline: str
    refused: bool
    reason: str
    findings: list[Finding]


class ClimbState(CamelModel):
    """One step of the trace: the build at one altitude."""

    step: int
    phase: ClimbPhase
    label: str
    description: str
    active_regions: list[str]
    elapsed_seconds: int
    altitude_m: float
    ceiling_a2_c: float
    ceiling_a3_c: float
    ceiling_a4_c: float
    # The class lines' spread: the highest minus the lowest.
    class_spread_c: float
    build_ceiling_c: float
    build_class: str
    extended_rating_worth_c: float
    next_tdp_ceiling_c: float | None
    counters: list[Counter]
    cycle_cost: int = 1


class ClimbResponse(CamelModel):
    build: Build
    trace: list[ClimbState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class BuildRequest(CamelModel):
    """The body of ``POST /api/climb``; the defaults are DCI-127's build."""

    config: str = "8x25-sas3"
    tdp: int = 150
    altitude_m: int = 0


class OrderableRequest(CamelModel):
    """The body of ``POST /api/orderable``: the warmest the room gets, and the
    site's altitude."""

    room: float = Field(35, ge=5, le=50)
    altitude: int = Field(1600, ge=0, le=3048)


class OrderableCell(CamelModel):
    config: str
    config_label: str
    tdp_watts: int
    supported: bool
    ceiling_c: float | None
    margin_c: float | None
    limit_class: str
    lit: bool
    lit_up_to_m: int | None


class OrderableRow(CamelModel):
    id: str
    label: str


class OrderableResponse(CamelModel):
    room_c: float
    altitude_m: int
    count: int        # cells whose ceiling reaches the room
    total: int        # cells in the grid
    supported: int    # cells Table 1 does not mark "*"
    rows: list[OrderableRow]
    tdps: list[int]
    cells: list[OrderableCell]
    title: str
    intro: str
    how_to_read: str
    reading: str      # whose rule picks the ceiling
    source_note: str  # how the cells were read
    source_url: str


class Choice(CamelModel):
    id: str
    label: str


class Field_(CamelModel):
    id: str
    label: str
    choices: list[Choice]


class Options(CamelModel):
    fields: list[Field_]
    defaults: dict[str, str]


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
    # The build the trace page opens for this use case, as option values.
    build: dict[str, str] | None = None
