"""Data models for the Dell PowerEdge R7715 digital twin.

snake_case in Python, camelCase over the wire.

The subject is a 2U, one-socket server for AMD EPYC 9005 with eighteen
processors on Dell's menu. The lesson is outside the box: **software licensed
per core decides which processor is cheapest per unit of work**, and the twin
draws that as one straight line per processor.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",   # the front drive bays
    "cooling",   # the fans and the processor's heat sink or cold plate
    "cpu",       # the one EPYC processor
    "dimm",      # a bank of twelve DIMM slots
    "riser",     # the PCIe risers and the OCP slot
    "power",     # the power supplies
]

RateModel = Literal["amd-clocks", "cube-root"]
HardwareBasis = Literal["dell-listed", "flat"]

LicencePhase = Literal[
    # The story (and the same story with liquid cooling priced in).
    "no-licence",
    "licence-starts",
    "most-cores-lose",
    "licence-bites",
    "f-series-wins",
    "fewer-faster-cores",
    "licence-is-the-server",
    "sixteen-cores-wait",
    "sixteen-cores-win",
    # The catalog item's estimate: one phase per point on its axis.
    "estimate-no-licence",
    "estimate-60",
    "estimate-100",
    "estimate-130",
    "estimate-190",
    "estimate-550",
    "estimate-1000",
    "estimate-2000",
    "estimate-5000",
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


class MenuRow(CamelModel):
    """One processor as Dell's page and AMD's page list it. Nothing computed
    except the heat-sink fit, which is the TDP against Dell's 240 W label."""

    id: str
    model: str
    cores: int
    threads: int
    tdp_w: int
    base_ghz: float
    cache_mb: int
    price_delta_usd: float
    listed_price_usd: float
    all_core_ghz: float
    max_ghz: float
    amd_list_usd: int
    fits_default_heatsink: bool
    f_series: bool
    amd_url: str


class Assumptions(CamelModel):
    """Everything the cost model takes as given, with what is an estimate."""

    model: RateModel = "amd-clocks"
    hardware: HardwareBasis = "dell-listed"
    years: int = Field(4, ge=1, le=10)
    liquid_over_limit: bool = False
    energy_usd_per_kwh: float = Field(0.0, ge=0.0, le=2.0)
    flat_hardware_usd: float = 20_000.0
    uncore_w: float = 60.0


class CostRequest(Assumptions):
    """A reader's own assumptions and a licence price."""

    licence_per_core_year: float = Field(0.0, ge=0.0, le=100_000.0)


class PartCost(CamelModel):
    """One processor at one licence price."""

    id: str
    model: str
    cores: int
    tdp_w: int
    rate: float               # work per core
    work: float               # cores x rate
    hardware_usd: float
    hardware_year_usd: float
    licence_year_usd: float
    energy_year_usd: float
    cost_year_usd: float
    cost_per_work: float
    fits_default_heatsink: bool
    best: bool


class PartLine(CamelModel):
    """cost per unit of work = intercept + slope x licence: one line per part."""

    id: str
    model: str
    cores: int
    intercept: float
    slope: float
    on_envelope: bool


class Crossover(CamelModel):
    """The licence at which the cheapest part changes, computed from the lines."""

    licence_per_core_year: float
    from_id: str
    to_id: str


class Basis(CamelModel):
    """What the numbers rest on, in words the page can print beside them."""

    estimate: bool            # True when the rate or the hardware price is an estimate
    work_unit: str
    rate: str
    hardware: str
    estimates: list[str]


class LicenceState(CamelModel):
    """One step of the trace: one licence price, and the part it picks."""

    step: int
    phase: LicencePhase
    label: str
    description: str
    active_regions: list[str]
    licence_per_core_year: float
    best: str
    best_model: str
    best_cores: int
    best_tdp_w: int
    best_cost_per_work: float
    watts_per_core: float
    fits_default_heatsink: bool
    hardware_year_usd: float
    licence_year_usd: float
    energy_year_usd: float
    cost_year_usd: float
    licence_share_pct: float
    runner_up: str
    runner_up_cost_per_work: float
    most_cores_cost_per_work: float
    fewest_fast_cores_cost_per_work: float
    table: list[PartCost]
    estimate: bool
    elapsed_seconds: int
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    # What is sourced and what is not.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class ContrastLink(CamelModel):
    """A sibling twin whose lesson sits beside this one."""

    twin: str
    title: str
    frontend_port: int
    note: str


class LicenceResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[LicenceState]
    menu: list[MenuRow]
    assumptions: Assumptions
    basis: Basis
    lines: list[PartLine]
    crossovers: list[Crossover]
    contrast: list[ContrastLink]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class CostAnswer(CamelModel):
    """``POST /api/cost``: the menu at one licence under a reader's assumptions."""

    assumptions: Assumptions
    basis: Basis
    licence_per_core_year: float
    best: str
    best_model: str
    fits_default_heatsink: bool
    licence_share_pct: float
    table: list[PartCost]
    lines: list[PartLine]
    crossovers: list[Crossover]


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
    # The licence price this use case pays, for the "See it on the curve" link.
    licence_per_core_year: float | None = None
