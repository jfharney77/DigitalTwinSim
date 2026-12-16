"""Data models for the PowerEdge R760xa digital twin.

snake_case in Python, camelCase over the wire. The frontend's types.ts
mirrors these by hand.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # a front or rear GPU card position
    "storage",     # drive bay/backplane, boot module
    "cooling",     # hot-swap fans
    "cpu",         # processor socket + heatsink
    "memory",      # DDR5 DIMM banks
    "power",       # power supplies
    "expansion",   # rear PCIe risers, OCP 3.0 NIC slot
    "management",  # iDRAC, control panels
    "board",       # system board
]

PowerPhase = Literal["racked", "power", "post", "gpuinit", "load", "sustained", "done"]


class ChassisRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Depth for the isometric view, in map units.
    z: float | None = None
    height: float | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ChassisAnatomy(CamelModel):
    """One server chassis, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChassisRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str


class PowerOnState(CamelModel):
    """One step from a racked server to a finished GPU job."""

    step: int
    phase: PowerPhase
    label: str
    description: str
    active_regions: list[str]
    power_watts: int
    fan_percent: int = Field(ge=0, le=100)
    elapsed_seconds: int
    cycle_cost: int = 1
    # One entry per fitted card, in the order the slots are filled.
    gpu_watts: list[int]
    # The part of it drawn in front of the processors.
    front_gpu_watts: int
    cpu_watts: tuple[int, int]
    gpu_zone_cfm: float
    # The hero counter: temperature the front cards add to the processors' air.
    processor_inlet_above_room_c: float
    processor_inlet_c: float
    # Share of all-to-all GPU pairs that cross the processor-to-processor link.
    peer_bytes_cross_socket: float
    peer_pairs_total: int
    peer_pairs_cross_socket: int
    peer_pairs_bridged: int
    gpu_bridge: bool
    psu_rating_w: int
    one_supply_covers: bool


class CardSlot(CamelModel):
    slot: int
    riser: str
    cpu: int
    card: str
    watts: int
    front: bool


class BuildInfo(CamelModel):
    id: str
    label: str
    config: Literal["dw", "sw"]
    bridge: bool
    card: str
    card_watts: int
    card_watts_basis: str
    cpu_tdp_w: int
    supply: str
    psu_rating_w: int
    cards: list[CardSlot]


class FlowPoint(CamelModel):
    """The sustained-load rise at another assumed airflow."""

    cfm: int
    rise_c: float


class PowerOnResponse(CamelModel):
    intro: str = ""
    trace: list[PowerOnState]
    viz: Viz | None = None
    build: BuildInfo | None = None
    flow_sensitivity: list[FlowPoint] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)


class ExchangeCard(CamelModel):
    slot: int
    cpu: int


class ExchangeHop(CamelModel):
    """One link used by an exchange, and what one card sends over it, one way."""

    from_slot: int
    to_slot: int
    link: Literal["bridge", "pcie"]
    crosses_sockets: bool
    rate_gb_per_s: float
    gb: float
    seconds: float
    slowest: bool


class ExchangeAlgorithm(CamelModel):
    id: Literal["ring", "pair-first"]
    label: str
    seconds: float
    hops: list[ExchangeHop]


class ExchangeTime(CamelModel):
    algorithm: Literal["ring", "pair-first"]
    bridge: bool
    seconds: float


class ExchangeResponse(CamelModel):
    build_id: str
    gb: float
    bridge: bool
    cards: list[ExchangeCard]
    pcie_link: str
    pcie_gb_per_s: float
    bridge_gb_per_s: float
    explain: str
    algorithms: list[ExchangeAlgorithm]
    # The same exchange with the bridge taken off and put on.
    compare: list[ExchangeTime]
    assumptions: list[str]


class ClassLimit(CamelModel):
    """What Dell's tables say about one build at one ASHRAE class."""

    class_id: str
    verdict: str
    part: str
    note: str
    table: str
    limit_c: float | None


class BuildLimit(CamelModel):
    build_id: str
    label: str
    ceiling_c: float | None
    ceiling_class: str
    binding_part: str
    binding_note: str
    binding_table: str
    classes: list[ClassLimit]


class LimitsResponse(CamelModel):
    altitude_m: int
    cpu_tdp_w: int
    dimm: str
    source: str
    rows: list[BuildLimit]
    notes: list[str]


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
    build_id: str = "dw4"
