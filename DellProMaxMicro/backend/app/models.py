"""Data models for the Dell Pro Max Micro twin.

snake_case in Python, camelCase on the wire. The subject is one render on a
three-litre workstation fed by one external adapter: six loads in one ledger
(processor, card, memory, storage, platform, ports), a sharing rule for when
the two chips together want more than the adapter gives, and a two-node
shared-air model that can cap either chip by heat before the ledger does.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "mains",       # the wall outlet
    "adapter",     # the external AC adapter: the only AC-to-DC conversion
    "peripheral",  # devices the ports feed
    "dcin",        # the DC-in jack: where the budget enters
    "usb",         # USB ports, front and rear
    "cpu",         # the desktop Core Ultra 200S processor and its cooler
    "gpu",         # the 70 W workstation card in the PCIe slot
    "memory",      # two DDR5 CSoDIMMs
    "storage",     # two M.2 2280 SSD slots
    "cooling",     # the shared intake and exhaust
    "regulator",   # on-board regulators and the rest of the platform
]

Zone = Literal["outside", "chassis"]

RenderPhase = Literal[
    "idle",       # a desktop, nothing running
    "viewport",   # interactive work in a 3D viewport
    "burst",      # the render starts: the processor at PL2 for its window
    "sustained",  # the rest of the ten-minute render: PL1 and the card at 70 W
    "done",       # the render finished
]

ShareRule = Literal["cpu-first", "gpu-first", "proportional"]
LimitedBy = Literal["demand", "heat", "adapter"]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class DeskRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class DeskAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DeskRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerState(CamelModel):
    """One stretch of the render at constant demand; pure data."""

    step: int
    phase: RenderPhase
    label: str
    description: str
    active_regions: list[str]
    scenario: str
    share_rule: ShareRule
    adapter_rating_watts: float = Field(gt=0)
    # What each load asks for (W).
    cpu_demand_watts: float = Field(ge=0)
    gpu_demand_watts: float = Field(ge=0)
    memory_watts: float = Field(ge=0)
    storage_watts: float = Field(ge=0)
    platform_watts: float = Field(ge=0)
    ports_watts: float = Field(ge=0)
    # What the two chips get, and what was removed from each and why.
    cpu_watts: float = Field(ge=0)
    gpu_watts: float = Field(ge=0)
    cpu_heat_cut_watts: float = Field(ge=0)
    gpu_heat_cut_watts: float = Field(ge=0)
    # Hero counter: processor watts the sharing rule took back to stay
    # inside the adapter.
    cpu_given_back_watts: float = camel("cpuGivenBackWatts", ge=0)
    gpu_given_back_watts: float = Field(ge=0)
    # Ledger totals.
    demand_watts: float = Field(ge=0)
    system_watts: float = Field(ge=0)
    headroom_watts: float
    # Hero counter: what the loads asked of the adapter beyond its rating,
    # after heat had capped the chips. The sharing rule removes exactly this.
    over_budget_watts: float = camel("overBudgetWatts", ge=0)
    # Counted from the anatomy: AC-to-DC supplies inside the chassis.
    internal_power_supplies: int = camel("internalPowerSupplies", ge=0)
    # Shared air.
    cpu_inlet_c: float
    cpu_c: float
    gpu_c: float
    cpu_limited_by: LimitedBy
    gpu_limited_by: LimitedBy
    # Running total of processor energy the rule took back, in Wh.
    cpu_given_back_wh_total: float = Field(ge=0)
    elapsed_seconds: int
    duration_seconds: int = Field(gt=0)
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str


class RenderResponse(CamelModel):
    trace: list[PowerState]
    viz: Viz | None = None
    scenario: str
    adapter_rating_watts: float
    volume_litres: float
    intro_title: str = ""
    intro: str = ""


class TimeRange(CamelModel):
    """Extra seconds, at the low and high power-to-speed exponent."""

    low_seconds: float = Field(ge=0)
    high_seconds: float = Field(ge=0)


class ValueRow(CamelModel):
    scenario: str
    title: str
    adapter_watts: float
    ports_watts: float
    job_seconds: int
    processor_job: TimeRange
    card_job: TimeRange


class ValueResponse(CamelModel):
    """What the 280 W adapter buys, in seconds. Every figure is an estimate."""

    estimated: bool = True
    baseline_adapter_watts: float
    exponent_low: float
    exponent_high: float
    rows: list[ValueRow]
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
