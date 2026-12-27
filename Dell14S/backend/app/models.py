"""Data models for the Dell 14S and 16S twin. snake_case in Python, camelCase
over the wire; ``frontend/src/types.ts`` matches by hand."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "soc", "memory", "storage", "wireless", "io", "power", "battery",
    "display", "cooling", "audio",
]

DayPhase = Literal["boot", "productivity", "call", "streaming", "video", "sleep"]

Basis = Literal["dell-claim", "borrowed", "estimate"]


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


class DayState(CamelModel):
    """One stretch of the day. ``drawn_wh`` and ``battery_wh_remaining`` are
    at the end of the stretch and add to the 70 Wh pack."""

    step: int
    phase: DayPhase
    label: str
    description: str
    active_regions: list[str]
    platform_watts: float
    panel_watts: float
    system_watts: float
    drawn_wh: float
    battery_wh_remaining: float
    hours_left: float
    basis: Basis
    claim_hours: int | None = None
    # 70 / claim_hours, unrounded.
    claim_watts: float | None = None
    claim_processor: str | None = None
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    cycle_cost: int = 1


class DayResponse(CamelModel):
    trace: list[DayState]
    viz: Viz | None = None
    config: str
    battery_wh: float
    intro_title: str = ""
    intro: str = ""


class ComparedClaim(CamelModel):
    machine: str
    name: str
    workload: str
    hours: int
    claim_watts: float
    processor: str
    memory: str
    storage: str
    test: str
    conditions: str
    panel_estimate_watts: float
    platform_remainder_watts: float
    # One platform figure shared by both machines, plus this machine's panel.
    # None where Dell tested that workload and processor on one machine only.
    shared_model_watts: float | None = None
    residual_percent: float | None = None
    source: SourceLink


class RatioSplit(CamelModel):
    machine: str
    name: str
    streaming_hours: int
    productivity_hours: int
    ratio: float


class Finding(CamelModel):
    id: str
    title: str
    text: str


class CompareResponse(CamelModel):
    battery_wh: float
    claims: list[ComparedClaim]
    ratios: list[RatioSplit]
    ratio_of_ratios: float
    streaming_factor: float
    productivity_factor: float
    findings: list[Finding]
    estimate_note: str
    conflicts: list[str]
    not_published: list[str]


class MixRow(CamelModel):
    """One workload on one machine and screen. ``hours`` is Dell's claim where
    ``basis`` is "dell-claim", else 70 Wh over the estimated watts."""

    workload: str
    hours: float
    watts: float
    basis: Basis
    processor: str
    tested_on: str


class MixScreen(CamelModel):
    """"Dell's figures only" (``panel`` None) or one "my screen" choice, with
    the equal-thirds answer already worked."""

    id: str
    label: str
    panel: str | None = None
    nits: int
    rows: list[MixRow]
    equal_thirds_watts: float
    equal_thirds_hours: float
    mean_of_hours: float


class MixMachine(CamelModel):
    machine: str
    name: str
    screens: list[MixScreen]


class MixResponse(CamelModel):
    battery_wh: float
    # The first line of the panel: a mix describes no shipped unit.
    lead: str
    mean_note: str
    need_note: str
    dell_note: str
    screen_note: str
    test_note: str
    default_need_hours: int
    machines: list[MixMachine]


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
