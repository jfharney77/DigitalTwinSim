"""Data models for the PowerEdge XE8640 digital twin.

snake_case in Python, camelCase over the wire. The subject is a 4U server
with four 700 W H100 GPUs whose heat travels by liquid for a few centimetres
and then leaves the box as air, so every step carries a small heat ledger:
``liquid_loop_watts`` is what the closed GPU loops carry, ``air_watts`` is
what the room has to remove (always all of ``it_watts``), and
``facility_water_watts`` exists to be 0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.flow import FlowPath
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # the four SXM H100 modules, each under a liquid cold plate
    "pump",        # a pump in a GPU's closed loop (count is illustrative)
    "radiator",    # where the loops give their heat to the air
    "fan",         # fans: mid tray and front
    "compute",     # the two Xeon processors
    "memory",      # DDR5 DIMMs
    "network",     # PCIe Gen5 slots and the network cards in them
    "storage",     # front drive bay
    "power",       # the four power supplies
    "management",  # iDRAC
    "external",    # outside the chassis: the facility water this server has none of
]

#: Kinds that turn electricity into heat inside the chassis.
HEAT_KINDS: frozenset[str] = frozenset(
    {"gpu", "pump", "fan", "compute", "memory", "network", "storage", "power",
     "management"}
)

PowerOnPhase = Literal[
    "off",       # racked, cabled, dark
    "power",     # AC on, supplies up, iDRAC awake
    "cooling",   # fans and loop pumps spin up and are checked
    "post",      # the two Xeons boot
    "gpu",       # the four-GPU baseboard is released and enumerated
    "load",      # GPUs go to load
    "steady",    # full load: the long stage
    "fault",     # pump-out scenario: one loop pump has stopped
    "shutdown",  # pump-out scenario: a second pump stops and power is cut
]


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
    """The chassis floorplan, annotated. ``width``/``height`` set the viewBox."""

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
    flow_paths: list[FlowPath] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the server's life; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    active_regions: list[str]
    # Power turned into heat inside the chassis. GPU and CPU ceilings are
    # Dell's; every other figure in the budget is an illustrative estimate.
    it_watts: int = Field(ge=0)
    gpu_watts: int = Field(ge=0)
    # Heat the closed GPU loops carry to the radiator: the GPUs' heat.
    liquid_loop_watts: int = Field(ge=0)
    # Heat that reaches the fans' air directly, without a liquid loop.
    direct_air_watts: int = Field(ge=0)
    # Everything the room removes as air. Equals it_watts on every step.
    air_watts: int = Field(ge=0)
    # Heat carried out by building water. Exists to be zero.
    facility_water_watts: int = Field(ge=0)
    # Three of the four 2,800 W supplies (3+1).
    psu_usable_watts: int
    psu_headroom_watts: int
    pumps_running: int = Field(ge=0, le=4)
    # Volume of air needed at an illustrative 15 K rise, at the chosen
    # altitude (thinner air, more volume).
    airflow_cfm: int = Field(ge=0)
    # The rise if the fans moved only the sea-level volume; 0 with no heat.
    air_rise_at_sea_level_flow_k: float = Field(ge=0)
    # Dell's ASHRAE A2 limit at the chosen altitude.
    inlet_limit_c: float
    altitude_m: int
    elapsed_seconds: int
    cycle_cost: int = 1


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to GPU servers;
    # spell out Dell and NVIDIA jargon (HGX, SXM, NVSwitch, DPU, ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "one four-GPU HGX board per chassis"
    # Server regions this category slots into (ids from anatomy.py).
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
