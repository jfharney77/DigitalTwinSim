"""Data models for the Dell PowerEdge R360 digital twin.

Same conventions as the other twins: snake_case in Python, camelCase over
the wire. The subject is a one-socket 1U server bought for a room that is not
a data hall. The one idea is that **the room decides what may go in the
box**: Dell's A3/A4 list takes out the 95 W processor, the BOSS-N1 boot
module, the A2 GPU, cards over 25 W and the single supply, and the class the
build keeps decides how long the closet can run once its cooling stops.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # the one Xeon socket
    "heatsink",    # the 1U STD or Performance heat sink
    "dimm",        # four DDR5 UDIMM slots
    "cooling",     # the four fan positions
    "storage",     # the front drive cage
    "riser",       # the butterfly riser and its two low-profile slots
    "boot",        # the BOSS-N1 M.2 boot module
    "gpu",         # the NVIDIA A2, when fitted
    "raid",        # the internal PERC slot
    "network",     # the Broadcom 5720 LOM
    "management",  # iDRAC9
    "power",       # the two hot-plug supplies
]

ClosetPhase = Literal[
    "build",          # the buyer's choices
    "rules",          # Dell's rules answer: the highest class the build keeps
    "outlet",         # the supply against the wall outlet
    "altitude",       # each class's ceiling at the site's altitude
    "cooling-stops",  # noon: the closet's air conditioner trips
    "heating",        # the closet warms, crossing each ceiling in turn
    "outcome",        # where the afternoon leaves the build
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


class RoomModel(CamelModel):
    """The closet's constants: every one illustrative."""

    c_kj_per_k: float
    ua_w_per_k: float
    it_watts: float
    building_c: float
    tau_hours: float
    settles_c: float
    initial_gradient_c_per_h: float
    estimated: bool = True


class ClassRow(CamelModel):
    """One ASHRAE class at the site: its derated ceiling, whether the build
    may claim it, and when the closet crosses it."""

    id: str
    sea_level_c: float
    ceiling_c: float
    slope_m_per_c: int
    allowed: bool
    crossing_hours: float | None   # closed form; None if never reached


class Build(CamelModel):
    """The build the trace follows, and what Dell's rules say about it."""

    cpu: str
    cpu_family: str
    cpu_cores: int
    cpu_tdp_watts: int
    slot: str
    slot_label: str
    gpu: bool
    card: str
    card_label: str
    psus: int
    psu_type: str
    psu_label: str
    outlet_v: int
    altitude_m: int
    slopes: str
    # "A4", "A3", "A2" or "" when no class takes it.
    highest_class: str
    # One line for the verdict badge.
    headline: str
    refused: bool
    reason: str
    ceiling_c: float | None
    blocking: list[str]          # what keeps it out of A3 and A4, in words
    findings: list[Finding]
    classes: list[ClassRow]
    room: RoomModel


class ClosetState(CamelModel):
    """One step of the trace."""

    step: int
    phase: ClosetPhase
    label: str
    description: str
    active_regions: list[str]
    # Illustrative seconds since the build was opened (the clock).
    elapsed_seconds: int
    # Hours since the closet's cooling stopped (0 before it does).
    hours_since_cooling_stopped: float
    closet_c: float
    # Each class's ceiling at the site's altitude, and the build's own.
    ceiling_a2_c: float
    ceiling_a3_c: float
    ceiling_a4_c: float
    build_ceiling_c: float
    # The build's ceiling minus the closet; negative once it is crossed.
    headroom_c: float
    # Parts Dell's A3/A4 list refuses in this build.
    parts_blocking_a3: int
    counters: list[Counter]
    cycle_cost: int = 1


class ClosetResponse(CamelModel):
    build: Build
    trace: list[ClosetState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


class BuildRequest(CamelModel):
    """The body of ``POST /api/closet``; defaults are the default build."""

    cpu: str = "6377P"
    slot: str = "boss"
    gpu: str = "no"
    card: str = "none"
    psus: int = 2
    psu_type: str = "600-platinum"
    outlet_v: int = 120
    altitude_m: int = 0
    slopes: str = "manual"


class LeversRequest(BuildRequest):
    """The body of ``POST /api/levers``: a build and the two sliders."""

    it_watts: float = Field(500, ge=100, le=500)
    ua: float = Field(15, ge=15, le=120)


class LeverRow(CamelModel):
    """One lever's answer: when the closet crosses the ceiling."""

    id: str          # as-built | swap | shed | ventilate | both
    label: str
    class_id: str
    limit_c: float
    it_watts: float
    ua_w_per_k: float
    hours: float | None   # None: never crossed


class LeverHold(CamelModel):
    """What it takes never to cross a ceiling."""

    class_id: str
    limit_c: float
    ua_w_per_k: float | None
    airflow_l_per_s: float | None
    airflow_cfm: float | None
    message: str


class LeverCurve(CamelModel):
    hours: list[float]
    as_built_c: list[float]
    yours_c: list[float]


class LeversResponse(CamelModel):
    refused: bool
    it_watts: float
    ua_w_per_k: float
    walls_ua_w_per_k: float
    building_c: float
    rows: list[LeverRow]
    holds: list[LeverHold]
    best_ids: list[str]
    swaps: list[str] = Field(default_factory=list)
    match_ua_w_per_k: float | None = None
    match_airflow_l_per_s: float | None = None
    curve: LeverCurve | None = None
    lead: str
    building_note: str
    security_note: str
    node_note: str
    estimate_note: str


class Choice(CamelModel):
    id: str
    label: str


class Field_(CamelModel):
    id: str
    label: str
    choices: list[Choice]


class Options(CamelModel):
    """What ``/api/closet`` accepts, so the UI hard-codes none of it."""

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
