"""Data models for the Dell 15 twin. snake_case in Python, camelCase over the
wire; ``frontend/src/types.ts`` matches by hand."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "soc", "gpu", "memory", "storage", "wireless", "io", "power", "battery",
    "display", "cooling",
]

ChannelPhase = Literal[
    "boxed", "boot", "enumerate", "brand", "render", "upgrade", "reboot",
    "render2", "done",
]

Bound = Literal["memory", "compute"]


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


class ChannelState(CamelModel):
    """One step. The memory figures describe the modules installed at the end
    of the step; ``attainable_gflops`` is what the pass gets on them, whether
    or not it is running (``rendering``).

    ``peak_gbps + bandwidth_left_on_the_table_gbps == max_gbps`` on every
    step."""

    step: int
    phase: ChannelPhase
    label: str
    description: str
    active_regions: list[str]
    modules: int
    module_gb: int
    module_layout: str
    channels: int
    memory_width_bits: int
    speed_mts: int
    peak_gbps: float
    max_gbps: float
    bandwidth_left_on_the_table_gbps: float
    graphics_brand: str
    peak_gflops: float
    ridge_flop_per_byte: float
    workload_flop_per_byte: float
    attainable_gflops: float
    bound: Bound
    rendering: bool
    scanout_gbps: float
    scanout_share: float
    powered: bool
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    cycle_cost: int = 1


class RooflinePoint(CamelModel):
    flop_per_byte: float
    one_channel_gflops: float
    two_channel_gflops: float


class Roofline(CamelModel):
    """Both rooflines at this scenario's transfer rate, as points to draw."""

    points: list[RooflinePoint]
    peak_gflops: float
    ridge_one: float
    ridge_two: float
    workload_flop_per_byte: float
    note: str


class ChannelResponse(CamelModel):
    trace: list[ChannelState]
    viz: Viz | None = None
    scenario: str
    roofline: Roofline
    intro_title: str = ""
    intro: str = ""
    estimate_note: str = ""


class Scenario(CamelModel):
    id: str
    name: str
    summary: str


class LayoutRow(CamelModel):
    """One memory configuration run through ``app/memory.py``."""

    id: str
    chassis: str
    memory_type: str
    layout: str
    total_gb: int
    speed_mts: int
    channels: int
    peak_gbps: float
    graphics_brand: str
    ridge_flop_per_byte: float
    attainable_gflops: float
    listed_by_dell: bool
    note: str


class LayoutsResponse(CamelModel):
    lead: str
    rows: list[LayoutRow]
    workload_flop_per_byte: float
    peak_gflops: float
    estimate_note: str
    conflicts: list[str]
    not_read: list[str]
    findings: list[Stat]
    sources: list[SourceLink]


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
