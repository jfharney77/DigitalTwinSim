"""Data models for the Dell PowerEdge R760xs digital twin.

snake_case in Python, camelCase over the wire.

The subject is the cost-optimised 2U Xeon server and Dell's thermal
restriction matrix for it: **a build's warmest allowed room is the lowest
number in its row of Table 3**, and that number is often not the processor's.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",   # the front drive cage and the rear drive module
    "cooling",   # fan zone 1 and fans 2 to 6
    "cpu",       # the two Xeon processors
    "dimm",      # the DIMM rows
    "riser",     # the PCIe slots
    "boot",      # the BOSS-N1 boot card
    "power",     # the power supplies
]

RoomPhase = Literal[
    "big-disks",      # 250 W, 96 GB, 12 x 3.5-inch + rear, BOSS: 30 °C
    "cage-swapped",   # same processor, 64 GB, 16 x 2.5-inch: 35 °C
    "gpu-sets-it",    # 185 W, 8 x 3.5-inch, an A2: 30 °C
    "nothing-binds",  # 150 W, 32 GB, no backplane: 45 °C
    "boot-card",      # the same plus BOSS: 35 °C
    "gpu-refused",    # an A2 in 12 x 3.5-inch: not allowed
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


class BuildRequest(CamelModel):
    """A build by the ids ``GET /api/options`` lists."""

    cpu: str = "4514Y"
    dimm: str = "32-5200"
    config: str = "nobp"
    boss: bool = False
    gpus: int = 0
    psus: int = 2


class PartCell(CamelModel):
    """One of the build's Table 3 cells."""

    id: str           # cpu | dimm | gpu | boss
    label: str
    power: str
    max_c: int | None  # None: "Not supported"
    limiting: bool
    source: str


class Change(CamelModel):
    """One single change to a build, and the room it would allow."""

    label: str
    build: BuildRequest
    limit_c: int | None
    cage_swap: bool                # the change replaces the drive cage
    bays_before: int               # drive bays before and after (equal unless a cage swap)
    bays_after: int
    loses_three_five: bool         # the build had 3.5-inch bays and would have none
    cost: str                      # what a cage swap gives up, written out; "" otherwise


class RoomVerdict(CamelModel):
    """What Dell's tables say about one build."""

    build: BuildRequest
    limit_c: int | None            # the highest room temperature allowed; None = not allowed
    ashrae_class: str              # the highest class the build can claim; "" when refused
    cells: list[PartCell]
    limiting: list[str]            # labels of the parts at the limit
    every_part_ties: bool          # all parts at the limit: nothing in particular sets it
    class_binds: bool              # the class's own maximum is the limit
    exclusions: list[str]          # the extended-ambient exclusions met (each keeps it out of A3/A4)
    refused_by: str                # the row whose cell says "Not supported"; "" when allowed
    fan_zone1: str
    fans_2_6: str
    fan_cap_pct: int
    heat_sink: str
    changes: list[Change]
    best_change: str               # the twin's pick: highest limit, least given up; "" if none
    best_change_c: int | None
    best_change_cost: str          # the pick's cost when it is a cage swap; "" otherwise
    drives_only_fix_c: int | None  # higher limit reachable only by removing every drive bay


class RoomState(CamelModel):
    """One step of the story trace."""

    step: int
    phase: RoomPhase
    label: str
    description: str
    active_regions: list[str]
    verdict: RoomVerdict
    # Flattened for the charts: the room limit (0 when not allowed) and the best single change's.
    limit_c: float
    best_change_c: float
    elapsed_seconds: int
    cycle_cost: int = 1


class RoomResponse(CamelModel):
    trace: list[RoomState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class Option(CamelModel):
    id: str
    label: str


class Options(CamelModel):
    cpus: list[Option]
    dimms: list[Option]
    configs: list[Option]
    gpus: list[int]
    psus: list[int]
    default: BuildRequest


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
    build: BuildRequest | None = None
