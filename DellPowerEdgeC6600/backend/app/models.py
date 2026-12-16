"""Data models for the PowerEdge C6600 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, powerWatts, sledPhases, sledWatts,
neighboursDisturbed, ...), so the React frontend can consume responses
directly. None of the fields here camelize ambiguously, so no explicit
aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the Dell PowerEdge C6600: a 2U enclosure holding four
independent server sleds (single-socket AMD C6615, or dual-socket Intel
C6620, never mixed). The enclosure gives the sleds two power supplies, four
fans, and the boards that distribute and control them. Everything else, the
processor, memory, drives, network ports and the management controller, is
per sled. It is the deliberate counterpoint to the PhysicsMX7000 app, where
nothing in the chassis belongs to a sled, and to the VxRail twin, where the
nodes boot in lockstep and pool their drives.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializeAsAny

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "compute",       # one sled's processor and its DDR5 DIMMs
    "management",    # one sled's own iDRAC9 (its BMC)
    "network",       # one sled's own network ports (LOM, OCP 3.0, PCIe)
    "storage",       # the front drive bays wired to one sled
    "cooling",       # the four enclosure fans: shared
    "power",         # the two enclosure power supplies: shared
    "distribution",  # midplanes and power distribution board: shared
    "chassis",       # the chassis management board that runs fans and PSUs
]

#: The kinds that make up the shared plant: power, cooling, and the boards
#: that distribute and control them. Every other kind must be per sled.
PLANT_KINDS = ("cooling", "power", "distribution", "chassis")

# Chassis-level phases, in order. The sleds do not move through these
# together: each carries its own state in ``sled_phases``.
PowerOnPhase = Literal[
    "off",        # racked, no AC
    "standby",    # AC applied: PSUs, chassis board and four iDRACs wake
    "first",      # one sled is powered on by its owner; three stay in standby
    "staggered",  # the other sleds start when their owners ask: the long stage
    "running",    # four servers, four workloads, one set of fans
    "fault",      # sled 3 halts on a hardware fault; its neighbours carry on
    "service",    # sled 3 is pulled from the rear and its slot blanked
    "rejoin",     # a replacement sled boots alone
    "steady",     # four independent servers again
    # The shared-part scenario only (app/scenarios.py):
    "supply-fault",     # one supply dead, the other carrying the enclosure
    "supply-restored",  # replaced with the sleds running
    "board-fault",      # the power distribution board faults: all four dark
    "board-service",    # system off, supplies out, board out
    "board-restored",   # new board in, AC not yet back
]

#: What one sled is doing. Each sled has its own value on every step.
SledPhase = Literal["off", "standby", "post", "os", "failed", "removed"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ChassisRegion(CamelModel):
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


class ChassisAnatomy(CamelModel):
    """The enclosure map, annotated. ``width``/``height`` set the viewBox."""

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
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the enclosure's story; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the enclosure map lit up at this step.
    active_regions: list[str]
    # What each of the four sleds is doing, sled 1 first. They differ on
    # most steps: that is the point.
    sled_phases: list[SledPhase] = Field(min_length=4, max_length=4)
    # Each sled's own draw in watts, sled 1 first (illustrative).
    sled_watts: list[int] = Field(min_length=4, max_length=4)
    # Fans, chassis board and conversion loss in watts (illustrative).
    plant_watts: int
    # Wall draw of the enclosure: the four sleds plus the plant, exactly.
    power_watts: int
    # Shared fan speed, percent. Follows the hottest sled present.
    fan_percent: int = Field(ge=0, le=100)
    # What each sled's own draw would ask of the fans, percent, sled 1 first
    # (0 when off or removed); the sled whose request wins (lowest number on
    # a tie, None with nothing on); and the fan watts without that request.
    # The arbitration is this twin's reading and the watts are illustrative.
    fan_requests: list[int] = Field(min_length=4, max_length=4)
    fan_winner: int | None = None
    fan_watts_without_winner: int = 0
    # The four fans' own draw at the speed they run, and one supply's rating,
    # so the drawing types in neither constant (both illustrative).
    fan_watts: int = 0
    supply_watts: int = 0
    # Wall draw as a percentage of one supply (the rating is illustrative).
    supply_load_percent: float = Field(ge=0)
    # Power supplies online, 0 then 2.
    psus_online: int = Field(ge=0, le=2)
    # Management controllers answering, one per sled present and powered.
    bmcs_up: int = Field(ge=0, le=4)
    # Sleds running an operating system.
    sleds_in_os: int = Field(ge=0, le=4)
    # Things the sleds share beyond the power-and-cooling plant: processors,
    # memory, drives, network ports or management controllers serving more
    # than one sled. Counted from the map. Exists to be zero.
    shared_beyond_plant: int = Field(ge=0)
    # Healthy sleds whose state or draw changed because a neighbour failed,
    # was pulled, or came back. Counted from the trace. Exists to be zero.
    neighbours_disturbed: int = Field(ge=0)
    # Illustrative wall-clock seconds since AC was applied.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the staggered boots) gets more.
    cycle_cost: int = 1

class ScenarioState(PowerOnState):
    """A step of a failure scenario. The default trace carries neither field."""

    # Regions that have failed or are out for repair on this step.
    failed_regions: list[str] = Field(default_factory=list)
    # Sleds out of service at once for the repair under way, counted from
    # ``sled_phases``: 0 for a hot-swapped supply, 4 for the board.
    servers_down_for_one_repair: int = Field(ge=0, le=4)


class ScenarioInfo(CamelModel):
    """One failure scenario of ``/api/poweron``."""

    id: str
    title: str
    summary: str
    servers_down_for_one_repair: int = Field(ge=0, le=4)


class PowerOnResponse(CamelModel):
    # SerializeAsAny so a scenario's extra fields reach the wire.
    trace: list[SerializeAsAny[PowerOnState]]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class ScenarioPowerOnResponse(PowerOnResponse):
    """A scenario's answer. Its own type so that leveling, which rebuilds a
    model from its dump, keeps the scenario steps' extra fields."""

    trace: list[ScenarioState]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to multi-node servers;
    # spell out Dell jargon (sled, iDRAC, BOSS, OCP, ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Enclosure regions this category slots into (ids from anatomy.py).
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
