"""Data models for the Dell PowerEdge XE8545 digital twin.

snake_case in Python, camelCase over the wire.

The subject is one 4U air-cooled server sold with two GPU modules, and what
Dell's thermal table says about each: **the 80 GB A100 doubles the GPU memory
and takes the room from ASHRAE A2's 35 °C to 28 °C.**
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",   # the ten front drive bays
    "cooling",   # the six processor fans and the twelve GPU fans
    "cpu",       # the two EPYC processors
    "dimm",      # the DIMM banks
    "gpu",       # the four A100 SXM4 modules
    "fabric",    # the NVLink wiring on the GPU board
    "riser",     # the rear PCIe slots and the OCP NIC
    "power",     # the four power supplies
]

RoomPhase = Literal[
    "two-orders",        # the same server with each GPU module: memory and watts
    "two-ceilings",      # Table 33: 35 °C and 28 °C (the signature beat)
    "cool-hall",         # 25 °C: both in support
    "at-twenty-eight",   # 28 °C: the 80 GB build at its limit, iDRAC warns
    "past-twenty-eight", # 30 °C: the 80 GB build is out of support
    "a2-edge",           # 35 °C: the 40 GB build at A2's maximum
    "high-hall",         # 1,800 m: both ceilings fall 3 °C
]

Status = Literal["in-support", "warning", "out-of-support"]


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
    """A build and the room it stands in, by the ids ``GET /api/options`` lists."""

    gpu: str = "40"
    cpu: str = "7763"
    inlet_c: int = 25
    altitude_m: int = 0


class Verdict(CamelModel):
    """What Dell's tables say about one build in one room."""

    build: BuildRequest
    gpu_label: str
    gpu_memory_gb: int           # all four modules
    gpu_watts: int               # all four modules, at TDP
    cpu_label: str
    cpu_cores: int               # both sockets
    cpu_watts: int               # both sockets, at TDP
    system_watts: int            # GPU + CPU at TDP + the twin's estimate for the rest
    exceeds_one_psu: bool        # more than one 2,400 W supply carries
    ceiling_c: float             # the warmest supported inlet at this altitude
    sea_level_ceiling_c: float
    ceiling_set_by: str          # "ASHRAE A2" or the GPU row that binds
    ceiling_table: str
    ceiling_note: str            # Dell's cell text where a GPU row binds; "" for A2
    slope_assumed: bool          # an unprinted altitude slope was applied
    warning_c: int               # iDRAC's thermal warning threshold
    in_support: bool
    warning_logged: bool
    gpus_may_lower_power: bool   # Dell's "It is possible the GPUs may lower power"
    status: Status
    margin_c: float              # ceiling minus inlet; negative is out of support
    other_gpu: str               # the other module's id
    other_ceiling_c: float       # its ceiling at the same altitude
    other_memory_gb: int


class RoomState(CamelModel):
    """One step of the story trace: one hall, both builds."""

    step: int
    phase: RoomPhase
    label: str
    description: str
    active_regions: list[str]
    inlet_c: float
    altitude_m: int
    forty: Verdict
    eighty: Verdict
    # Flattened for the charts.
    ceiling40_c: float
    ceiling80_c: float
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
    gpus: list[Option]
    cpus: list[Option]
    inlet_min_c: int
    inlet_max_c: int
    altitude_max_m: int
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
