"""Data models for the PowerEdge T560 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, wallWatts, dataHallRequirements,
...), so the React frontend can consume responses directly. Field names here
were chosen so none camelizes ambiguously (the supplies are ``supply_a`` and
``supply_b``, not ``psu1``; the 28 °C and 35 °C acoustic figures are
``warm_idle_bels`` and ``hot_max_bels``). If you add one that does, pin it
with ``twinkit.models.camel(...)`` and check frontend/src/types.ts by hand.

The subject is the Dell PowerEdge T560: a two-socket tower server (4.5U if
laid on its side in a rack) for 4th and 5th Generation Intel Xeon Scalable
processors. A rack server is designed for a room built around it. A tower
is the server for a place with no such room, and so its binding constraints
are the ones an office has: one wall socket on an ordinary circuit, and a
person sitting next to the fans. The trace follows one working day of the
quietest build Dell tested, and keeps two ledgers the whole way: amperes at
the wall, and sound power against Dell's own acoustical categories.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "room",        # the office air the tower breathes in and out
    "outlet",      # one wall socket on an ordinary branch circuit
    "storage",     # the front drive bay and its backplane
    "raid",        # the front PERC storage controller behind the backplane
    "cooling",     # eight hot-swap fans in a wall across the chassis
    "cpu",         # two Intel Xeon Scalable sockets
    "memory",      # four banks of four DDR5 slots
    "power",       # two hot-swap power supplies at the top rear
    "management",  # iDRAC9 and its dedicated network port
    "network",     # the two 1 GbE ports on the board and the OCP 3.0 card
    "expansion",   # six PCIe slots
    "boot",        # the BOSS-N1 boot module
]

#: Everything that is part of the server. The other two kinds are the
#: building: the room's air and one wall socket.
CHASSIS_KINDS = frozenset(
    {
        "storage", "raid", "cooling", "cpu", "memory", "power", "management",
        "network", "expansion", "boot",
    }
)

# The phases of one office day, in order.
DayPhase = Literal[
    "off",        # delivered, standing beside a desk, unplugged
    "standby",    # plugged into a wall socket: iDRAC9 wakes on standby power
    "poweron",    # power button: main rails up, fans start
    "post",       # memory training and device discovery
    "idle",       # operating system up, nothing asked of it yet
    "work",       # office hours: steady work beside a person (the long stage)
    "warm",       # the air conditioning stops and the room reaches 28 °C
    "cordpull",   # one power cord is knocked out; the other supply carries on
    "settled",    # cord back, room cool, the tower idling into the night
]

#: How the sound figure on a step is known. ``idle`` and ``operating`` are
#: Dell's test modes and the figure is Dell's; ``silent`` is fans stopped;
#: ``unpublished`` means the fans are turning but Dell prints no figure for
#: that state, and the twin does not invent one.
SoundMode = Literal["silent", "idle", "operating", "unpublished"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class TowerRegion(CamelModel):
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


class TowerAnatomy(CamelModel):
    """The tower's side view, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[TowerRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Where power travels on the map (twinkit.flow); the rate is a trace field.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class DayState(CamelModel):
    """One stretch of the office day; pure data the renderer consumes."""

    step: int
    phase: DayPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # Volts at the wall socket: 0 unplugged, 120 plugged in (a North
    # American office; see the README for what changes at 230 V).
    wall_volts: int = Field(ge=0)
    # The DC ledger (illustrative watts). The three terms sum to dc_watts.
    standby_watts: int = Field(ge=0)     # iDRAC9 and the standby rail
    host_watts: int = Field(ge=0)        # processors, memory, the board
    peripheral_watts: int = Field(ge=0)  # fans, drives, controller, cards
    dc_watts: int = Field(ge=0)
    # The AC ledger. wall_watts is dc_watts over the supply efficiency; the
    # two supplies' inputs sum to it; and all of it ends up as heat in the
    # room, because there is nowhere else for it to go.
    wall_watts: int = Field(ge=0)
    supply_a_watts: int = Field(ge=0)
    supply_b_watts: int = Field(ge=0)
    room_heat_watts: int = Field(ge=0)
    # Amperes drawn from the one branch circuit, and what is left of the 12 A
    # a 15 A circuit may carry continuously.
    wall_amps: float = Field(ge=0)
    circuit_headroom_amps: float
    # How many supplies have AC on their cord: 0, 2, or 1 after the cord pull.
    supplies_carrying: int = Field(ge=0, le=2)
    room_temp_c: int
    fan_percent: int = Field(ge=0, le=100)
    # Sound. ``sound_bels`` is the A-weighted sound power level (LwA,m) Dell
    # declares for this state, or None where Dell declares none.
    sound_mode: SoundMode
    sound_bels: float | None = None
    sound_dba: int | None = None
    # Dell's acoustical category this figure falls in (1-5), 6 if it is
    # louder than category 5 allows, 0 where there is no figure to judge.
    acoustic_category: int = Field(ge=0, le=6)
    # The hero counter: how many things this build and this moment ask of
    # the building that an office does not have. Computed on every step from
    # the fields above; exists to be zero. ``requirements`` names them.
    data_hall_requirements: int = Field(ge=0)
    requirements: list[str] = Field(default_factory=list)
    # Illustrative minutes since the cords went in.
    elapsed_minutes: int
    # UI dwell ticks; the long stage (office hours) gets more.
    cycle_cost: int = 1


class CategoryLimit(CamelModel):
    """One of Dell's five acoustical categories and its sound-power limits."""

    category: int
    name: str
    idle_max_bels: float
    operating_max_bels: float
    meaning: str


class AcousticRow(CamelModel):
    """One column of Dell's T560 acoustical-performance table, judged against
    the category limits. The figures are Dell's; ``category`` is this twin's
    arithmetic on them."""

    column: str
    idle_bels: float
    operating_bels: float
    idle_dba: int
    operating_dba: int
    warm_idle_bels: float   # idle at 28 °C ambient
    hot_max_bels: float     # maximum loading at 35 °C ambient
    category: int           # 1-5, or 6 for "louder than category 5"
    office: bool            # category 1 or 2: Dell's two office categories


class SupplyRow(CamelModel):
    """One AC power supply Dell lists for the T560, judged against an
    ordinary 120 V, 15 A office circuit. Ratings and currents are Dell's;
    ``office_outlet`` is this twin's arithmetic on them."""

    name: str
    efficiency: str
    cord: str
    high_line_watts: int
    low_line_watts: int | None     # None: the supply does not run at 100-120 V
    low_line_amps: float | None    # Dell's maximum input current at low line
    office_outlet: bool
    reason: str


class DayResponse(CamelModel):
    trace: list[DayState]
    # The landing prose, leveled like every other block of text in the app
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The two published tables the trace is one row of.
    categories: list[CategoryLimit] = Field(default_factory=list)
    acoustics: list[AcousticRow] = Field(default_factory=list)
    supplies: list[SupplyRow] = Field(default_factory=list)
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out Dell jargon (PERC, BOSS, OCP, iDRAC, ...) on first use.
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
