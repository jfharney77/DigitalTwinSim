"""Data models for the Dell PowerEdge R7625 digital twin.

The subject is a 2U two-socket AMD EPYC 9004 server sold with one socket
filled. The one idea is that **the socket owns the slots**: every riser
slot, memory channel and accelerator position is wired to one processor, so
an empty socket takes them with it. The trace is a build, not a boot: eight
changes to one order, each judged by Dell's own table rows.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # an EPYC 9004 socket
    "dimm",        # one processor's twelve DIMM slots
    "cooling",     # the fan wall
    "storage",     # the front drive cage
    "rear",        # the rear drive module
    "riser",       # a riser position (1 to 4)
    "network",     # the OCP NIC 3.0 slot
    "management",  # iDRAC
    "power",       # the supplies
]

BuildPhase = Literal[
    "start",          # the build as picked (default: Dell's starting build)
    "add-gpu",        # two double-wide GPUs are added to it
    "second-socket",  # the second processor goes in
    "chassis",        # the 24 x 2.5-inch chassis
    "riser",          # Riser Config 4, the double-wide one
    "gpus",           # the two GPUs again
    "room",           # the room becomes ASHRAE A3
    "cpu-up",         # a 360 W EPYC 9654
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


class Finding(CamelModel):
    """One Dell rule as it applies to this build."""

    rule: str
    verdict: Literal["allows", "blocks", "refuses", "note"]
    text: str
    source: str   # the table or section
    quote: str    # Dell's words
    url: str
    verified: bool  # False: quoted from the spec, not re-read (shown as "reading")


class Counter(CamelModel):
    label: str
    value: str
    hero: bool = False


class Build(CamelModel):
    """The build at one step, and what Dell's rows say about it."""

    sockets: int
    cpu: str
    cpu_cores: int
    cpu_tdp_watts: int
    chassis: str
    chassis_label: str
    riser: int
    riser_label: str
    rear: bool
    gpu: str
    gpu_label: str
    gpu_count: int
    dimm_gb: int
    psus: int
    ashrae: str
    headline: str
    refused: bool
    reason: str
    findings: list[Finding]


class BuildState(CamelModel):
    """One step of the trace: one change to the build, judged."""

    step: int
    phase: BuildPhase
    label: str
    description: str
    active_regions: list[str]
    # Regions wired to an empty socket: drawn faint.
    absent_regions: list[str]
    elapsed_seconds: int
    build: Build
    sockets_filled: int
    dimm_slots_usable: int
    memory_bandwidth_gbps: float
    memory_gb: int
    slots_cpu1: int
    slots_cpu2: int
    lanes_cpu1: int
    lanes_cpu2: int
    configs_selectable: int
    a2_gpus_allowed: int
    dw_gpus_allowed: int
    processors_allowed_in_room: int
    blocking_rules: int
    counters: list[Counter]
    cycle_cost: int = 1


class BuildResponse(CamelModel):
    build: Build
    trace: list[BuildState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class BuildRequest(CamelModel):
    """The body of ``POST /api/build``; defaults are Dell's starting build."""

    sockets: int = 1
    cpu: str = "9124"
    chassis: str = "12x35"
    riser: int = 9
    rear: str = "no"
    gpu: str = "none"
    gpu_count: int = 0
    dimm_gb: int = 64
    psus: int = 1
    ashrae: str = "A2"


class Choice(CamelModel):
    id: str
    label: str


class Field_(CamelModel):
    id: str
    label: str
    choices: list[Choice]


class Options(CamelModel):
    fields: list[Field_]
    defaults: dict[str, str]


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
    # The build the trace page opens for this use case, as option values.
    build: dict[str, str] | None = None


class UpgradeRow(CamelModel):
    config: int
    risers: str
    kept: list[str]
    added: list[str]
    discarded: list[str]
    dw_max: int
    a2_max: int
    rear: bool


class UpgradeResponse(CamelModel):
    """One riser configuration compared with every two-processor one."""

    from_config: int
    from_risers: str
    dimm_sockets_added: int
    intro: str
    caveats: list[str]
    rows: list[UpgradeRow]
    source: str
    url: str
