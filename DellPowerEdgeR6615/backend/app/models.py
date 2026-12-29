"""Data models for the Dell PowerEdge R6615 digital twin.

snake_case in Python, camelCase over the wire.

The subject is a 1U, one-socket server for 4th-generation AMD EPYC whose
twelve DIMM slots sit on twelve memory channels, one each. Filling the board
fixes the bandwidth ceiling, so **module size is the only capacity choice**,
and a full board has no slot left to grow into.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",   # the front drive bays
    "cooling",   # one of the four fans
    "cpu",       # the one EPYC processor
    "dimm",      # one of the twelve DIMM slots, one per channel
    "riser",     # one of the three PCIe slots
    "power",     # the two power supplies
]

PopulatePhase = Literal[
    # the default trace
    "one-module",          # one 16 GB module on one channel
    "half-the-channels",   # six 64 GB modules
    "twelve-small",        # twelve 16 GB modules: the ceiling is reached
    "twelve-default",      # twelve of the shop page's 64 GB module
    "twelve-dense",        # twelve 128 GB modules
    "twelve-largest",      # twelve 256 GB modules: sixteen times the capacity
    "cores-share",         # what a core gets on 16 cores and on 128
    "beside-the-successor",  # the same 1.5 TB on the R6715
    # #scenario=outgrow
    "bought-full",
    "no-slot-left",
    "all-twelve-out",
    "refilled",
    # #scenario=room-to-grow
    "bought-half",
    "runs-at-half",
    "six-more",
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


class PopulateState(CamelModel):
    """One step: a set of DIMMs on the board and what it comes to. The trace
    is a sequence of builds, not a timeline, so it carries no clock."""

    step: int
    phase: PopulatePhase
    label: str
    description: str
    active_regions: list[str]
    dimms: int
    dimm_gb: int                 # 0 with nothing fitted
    spare_slots: int
    capacity_gb: int
    bus_mts: int
    # Channels x MT/s x 8 bytes. An upper bound, not a measurement.
    ceiling_gbs: float
    # Seconds to read every installed byte once at the ceiling; null when empty.
    sweep_seconds: float | None
    balanced: bool               # all twelve channels filled alike
    modules_removed: int         # taken out of the board so far in this story
    cpu: str
    cores: int
    per_core_gbs: float
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    basis: str


class PopulateResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[PopulateState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class BoardRequest(CamelModel):
    """A board by the ids ``GET /api/options`` lists."""

    dimms: int = 12
    dimm_gb: int = 64
    cpu: str = "9224"


class Growth(CamelModel):
    """The least work that doubles this board's capacity."""

    target_gb: int
    possible: bool
    dimm_gb: int
    modules_bought: int
    modules_removed: int
    ceiling_gbs: float
    text: str


class BoardVerdict(CamelModel):
    board: BoardRequest
    capacity_gb: int
    spare_slots: int
    bus_mts: int
    ceiling_gbs: float
    sweep_seconds: float
    balanced: bool
    balance_note: str
    module_basis: str
    module_note: str
    cores: int
    cpu_watts: int
    cpu_listed: bool
    per_core_gbs: float
    heatsinks: list[str]
    thermal_note: str
    growth: Growth


class Option(CamelModel):
    id: str
    label: str


class Options(CamelModel):
    counts: list[int]
    dimm_gb: list[int]
    cpus: list[Option]
    default: BoardRequest


class ThermalRequest(CamelModel):
    """One build for Dell's thermal restriction matrix, by the ids
    ``GET /api/thermal`` lists."""

    cpu: str = "9224"
    cage: str = "8x25-u2"
    dimm_gb: int = 64
    gpu: bool = False


class ThermalReason(CamelModel):
    """One cell the answer rests on."""

    part: str
    answer: str                  # as Dell prints it: "35 °C", "Require DLC", ...
    max_inlet_c: float | None
    table: str


class ThermalVerdict(CamelModel):
    request: ThermalRequest
    ctdp_watts: int              # the manual's band, not the shop page's watts
    cage_label: str
    answer: Literal["air", "liquid", "not-supported", "not-listed"]
    max_inlet_c: float | None    # at or below 900 m; null unless air cooling works
    binding: str                 # the part that sets it; "" when both agree
    reasons: list[ThermalReason]
    text: str


class ThermalCage(CamelModel):
    id: str
    front: str
    rear: str
    label: str
    gpu: bool                    # Dell's GPU table has a column for it


class ThermalRow(CamelModel):
    label: str
    ids: list[str]
    note: str
    cells: list[str]             # one per cage, in ``cages`` order


class ThermalMatrix(CamelModel):
    intro: str
    warmer: str
    source: str
    default: ThermalRequest
    cages: list[ThermalCage]
    cpus: list[ThermalRow]
    modules: list[ThermalRow]


class CurvePoint(CamelModel):
    dimms: int
    dimm_gb: int
    capacity_gb: int
    mts: int
    ceiling_gbs: float
    basis: str


class CurveLine(CamelModel):
    """One machine's full builds: capacity across, ceiling up."""

    id: str
    machine: str
    how: str
    twin_directory: str = ""
    twin_port: int = 0
    points: list[CurvePoint]


class Contrast(CamelModel):
    lines: list[CurveLine]
    note: str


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
    build: BoardRequest | None = None
