"""Data models for the PowerEdge R860 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend can consume responses
directly. No field name embeds a digit or an acronym, so the generated wire
names are the ones ``frontend/src/types.ts`` declares.

The subject is the Dell PowerEdge R860: four 4th Generation Intel Xeon
Scalable sockets and 64 DDR5 slots in 2U, on two power supplies. The twin
traces one question: can one supply carry the whole build, at the voltage the
feed delivers?
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # the front drive bay and the boot module
    "cooling",     # six fans
    "cpu",         # four processor sockets
    "memory",      # eight banks of eight DDR5 slots
    "pcie",        # eight PCIe slots and the network card slot
    "management",  # iDRAC9
    "power",       # two power supply bays
    "outlet",      # the two feeds the supplies plug into
]

# Trace phases, in order.
FeedPhase = Literal[
    "standby",         # AC applied; only the management controller is awake
    "post",            # four processors come out of reset
    "light-build",     # the light build runs on two 1,400 W supplies, 200 to 240 V
    "light-pull",      # one supply pulled: the other carries the light build
    "full-build",      # the full build on two 2,400 W supplies, 200 to 240 V
    "full-pull-high",  # one supply pulled at 200 to 240 V: the other carries it
    "low-line",        # the same build on a 100 to 120 V feed: 1+1 is lost
    "full-pull-low",   # one supply pulled at 100 to 120 V: the other cannot
    "restored",        # back on 200 to 240 V with both supplies
]

Line = Literal["high", "low"]
BuildId = Literal["light", "full"]
Tag = Literal["source", "estimate"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class NodeRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which processor socket the region belongs to (1 to 4); 0 for shared
    # parts. A memory bank is wired to exactly one socket.
    socket: int = 0
    # Memory banks only: how many DIMM slots the bank holds and over how many
    # channels, so the renderer can draw two slots per channel from data.
    slots: int = 0
    channels: int = 0
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class NodeAnatomy(CamelModel):
    """The map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[NodeRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class FeedState(CamelModel):
    """One step of the trace; pure data the renderer consumes.

    Watts are DC watts at the supplies' outputs unless the name says wall.
    Two sums hold on every step: ``carried + spare = offered`` and
    ``carried + shortfall = demand``."""

    step: int = Field(ge=0)
    phase: FeedPhase
    label: str
    description: str
    active_regions: list[str] = Field(default_factory=list)

    build: BuildId
    supply_id: str
    supply_label: str
    line: Line
    feed_volts: int
    supplies_present: int = Field(ge=0, le=2)

    processors_online: int = Field(ge=0)
    dimms_installed: int = Field(ge=0)
    memory_gb: int = Field(ge=0)
    memory_speed_mts: int = Field(ge=0)

    # The build's planning figure (always the whole build), and how much of it
    # is Intel's processor TDP and how much is the twin's estimates.
    build_watts: int = Field(ge=0)
    sourced_watts: int = Field(ge=0)
    estimated_watts: int = Field(ge=0)
    # What the build asks for on this step: 0 until it runs.
    demand_watts: int = Field(ge=0)

    # One supply's output at this feed's voltage, and what the supplies that
    # are present offer together.
    single_supply_watts: int = Field(ge=0)
    offered_watts: int = Field(ge=0)
    carried_watts: int = Field(ge=0)
    spare_watts: int = Field(ge=0)
    shortfall_watts: int = Field(ge=0)
    per_supply_watts: int = Field(ge=0)

    # The verdict: can one supply alone carry the build at this voltage?
    redundant_at_this_voltage: bool
    # ``single_supply_watts - build_watts``; negative when one supply cannot.
    headroom_watts: int
    survivor_load_percent: float = Field(ge=0)

    # Estimates: wall draw through an 80 PLUS minimum efficiency.
    efficiency_percent: float = Field(ge=0)
    wall_watts: int = Field(ge=0)
    wall_amps_per_feed: float = Field(ge=0)

    cycle_cost: int = Field(default=1, ge=1)


class SupplyRow(CamelModel):
    """One row of Dell's supply list. ``low_line_watts`` is ``None`` where
    Dell does not rate the supply for 100 to 120 V."""

    id: str
    label: str
    grade: str
    rated_watts: int
    voltage_range: str
    voltage_source: str
    high_line_watts: int
    high_line_source: str
    low_line_watts: int | None
    low_line_source: str
    # Dell's "peak power" lines. The guide gives no duration for either, so
    # the verdict never uses them.
    peak_high_watts: int
    peak_low_watts: int | None
    cord: str
    cord_source: str


class PartRow(CamelModel):
    id: str
    label: str
    qty: int
    watts_each: float
    watts: int
    tag: Tag
    source: str


class BuildRow(CamelModel):
    id: BuildId
    label: str
    summary: str
    supply_id: str
    parts: list[PartRow]
    watts: int
    sourced_watts: int
    estimated_watts: int
    processors: int
    cores: int
    dimms: int
    dimms_per_channel: int
    memory_gb: int
    memory_speed_mts: int


class VerdictRow(CamelModel):
    """One build on one supply at one voltage."""

    build: BuildId
    supply_id: str
    line: Line
    rated: bool
    single_supply_watts: int | None
    redundant: bool
    headroom_watts: int | None
    # The multiple of the estimated parts at which the verdict flips: above 1
    # the estimates could grow that far before a pass fails; below 1 they
    # would have to shrink that far for a fail to pass; 0 or less means no
    # estimate can save it. ``None`` where the supply is not rated.
    estimate_scale_at_flip: float | None
    reason: str


class ProcessorRow(CamelModel):
    """One processor Dell supports in the R860 (Technical Guide, Table 3),
    and what four of them leave of the largest low-line supply output."""

    id: str
    cores: int
    tdp_watts: int
    four_watts: int
    # ``largest_low_line - four_watts``: what is left for every other part.
    left_at_low_line_watts: int
    # Does the light build, with this processor in place of its own, keep
    # 1+1 on that supply at 100 to 120 V? The other parts are estimates.
    light_parts_redundant_low: bool
    # The highest inlet temperature Dell's air-cooling tables allow in the
    # chassis both builds use.
    inlet_limit_c: float
    inlet_note: str


class Arithmetic(CamelModel):
    """The sums the trace rests on, as data for the UI and the tests."""

    sockets: int
    cores_per_socket: int
    dimm_slots: int
    dimms_per_socket: int
    channels_per_socket: int
    memory_total_gb: int
    speed_one_per_channel_mts: int
    speed_two_per_channel_mts: int
    supply_bays: int
    supply_bays_source: str
    fans: int
    pcie_slots: int
    high_line_volts: int
    low_line_volts: int
    largest_low_line_watts: int
    largest_low_line_supply: str
    full_processor_watts: int
    sibling_supply_bays: int


class FeedResponse(CamelModel):
    trace: list[FeedState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw.
    viz: Viz | None = None
    arithmetic: Arithmetic | None = None
    supplies: list[SupplyRow] = Field(default_factory=list)
    builds: list[BuildRow] = Field(default_factory=list)
    matrix: list[VerdictRow] = Field(default_factory=list)
    processors: list[ProcessorRow] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out jargon (RDIMM, BOSS, PERC, OCP, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category slots into (ids from anatomy.py).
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
