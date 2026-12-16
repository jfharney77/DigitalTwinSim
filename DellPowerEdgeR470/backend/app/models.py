"""Data models for the Dell PowerEdge R470 digital twin.

snake_case in Python, camelCase over the wire. The subject is Dell's
thermal rule: the front cage, the fan and the heat sink decide which
processor a 1U one-socket server may take.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # the one Intel Xeon 6 processor
    "cooling",     # the heat sink: extended or remote
    "dimm",        # a bank of DDR5 DIMM slots
    "storage",     # the front drive cage
    "fan",         # the fan wall
    "riser",       # the PCIe risers
    "network",     # the OCP card
    "management",  # iDRAC
    "power",       # a power supply
]

# Phases, in order: the configurations the trace checks.
RulePhase = Literal["default", "two-cages", "350w", "ambient", "gaps"]

class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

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
    """The server drawn as a block map. ``width``/``height`` set the viewBox."""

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


class Verdict(CamelModel):
    """Dell's answer for one configuration, and the rule that decided."""

    status: Literal["supported", "not_supported", "unknown"]
    # not-listed | heatsink | fan | ambient | memory | gpu | psu | tables-disagree | none
    rule: str
    reason: str
    table: str         # the table or note the deciding rule was read from
    limit_w: int       # the binding processor limit, W; 0 when none applies
    headroom_w: int    # limit - TDP; negative when over; 0 when no limit
    tdp_w: int
    # The warm-room conditions a supported A3/A4 verdict was checked against.
    conditions: list[str] = Field(default_factory=list)


class BuildRequest(CamelModel):
    """One build to check; the ids are those ``GET /api/options`` lists."""

    cpu: str = "6505P"
    cage: str = "e3s-8"
    fan: str = "std"
    heatsink: str = "extended"
    ambient: str = "A2"
    dimm_gb: int = 64
    gpu: bool = False
    psus: int = 2


class Option(CamelModel):
    id: str
    label: str


class Options(CamelModel):
    cpus: list[Option]
    cages: list[Option]
    dimm_gb: list[int]


class RuleState(CamelModel):
    """One step: one configuration, checked."""

    step: int
    phase: RulePhase
    label: str
    description: str
    active_regions: list[str]
    cpu: str
    cpu_kind: str
    cores: int
    tdp_w: int
    cage: str
    cage_label: str
    fan: str
    heatsink: str
    ambient: str
    verdict: Verdict
    # The fitted, illustrative watts the standard fan's airflow carries
    # behind this cage; 0 where no Dell note to fit exists or the fan is HPR.
    illustrative_allowed_w: float
    # Flat copies for the shared charts.
    supported: int
    headroom_w: int
    cycle_cost: int = 1


class AirflowPoint(CamelModel):
    q: float
    fan_dp: float
    system_dp: float


class AirflowCurve(CamelModel):
    cage: str
    label: str
    k: float
    crossing_q: float
    allowed_w: float
    points: list[AirflowPoint]


class CpuRow(CamelModel):
    model: str
    kind: str
    cores: int
    tdp_w: int
    in_table: bool
    # Table 3's fan per cage id: "STD", "HPR SLVR", or "" when not listed.
    fans: dict[str, str]


class RuleResponse(CamelModel):
    trace: list[RuleState]
    viz: Viz | None = None
    airflow: list[AirflowCurve] = Field(default_factory=list)
    cpus: list[CpuRow] = Field(default_factory=list)
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell and AMD jargon on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category lives in (ids from anatomy.py).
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
    narrative: list[str]  # paragraphs
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)
