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


# --- DCI-120: what a person hears. Served by /api/listener, never by
# /api/office, so the office-day answer is the same bytes it was. ---------------

RoomId = Literal[
    "hard",     # the illustrative office with hard, furnished surfaces
    "treated",  # the same office with carpet and an absorbent ceiling
    "free",     # no room at all: only the floor reflects
]


class Listener(CamelModel):
    """Where the person sits. This is the request; everything else is derived."""

    distance_m: float = Field(1.0, ge=0.5, le=6.0)
    room: RoomId = "hard"
    towers: int = Field(1, ge=1, le=2)


class RoomOffset(CamelModel):
    """Sound pressure minus sound power at one distance, for one tower."""

    distance_m: float
    offset_db: float


class RoomModel(CamelModel):
    """One of the three rooms the listener can be put in. The dimensions and
    the absorption are illustrative; ``room_constant_m2`` and
    ``critical_distance_m`` are computed from them. All four are None for the
    free field, which has no walls to have them."""

    id: RoomId
    name: str
    basis: str
    length_m: float | None = None
    width_m: float | None = None
    height_m: float | None = None
    surface_m2: float | None = None
    absorption: float | None = None
    room_constant_m2: float | None = None
    critical_distance_m: float | None = None
    offsets: list[RoomOffset] = Field(default_factory=list)


class ListenerStep(CamelModel):
    """One step of the office day as the listener hears it.

    ``sound_bels`` and ``dell_bystander_dba`` are Dell's figures, copied from
    the trace. The other three are the twin's: sound pressure at the
    listener's chair, and the two parts it is the energy sum of. They are
    None where Dell declares no sound power to start from. This row carries
    no acoustical category on purpose: Dell's categories are limits on sound
    power, and a sound pressure must not be judged against them."""

    step: int
    phase: DayPhase
    sound_mode: SoundMode
    sound_bels: float | None = None
    dell_bystander_dba: int | None = None
    sound_at_listener_dba: float | None = None
    direct_dba: float | None = None
    reverberant_dba: float | None = None
    # The same step heard elsewhere, for the comparison table: one row per
    # room in the order of ``ListenerResponse.rooms``, one figure per distance
    # in the order of that room's ``offsets``. Empty where there is no figure.
    table_dba: list[list[float]] = Field(default_factory=list)


class BystanderCheck(CamelModel):
    """One cell of Dell's table held against the free-field formula at 1 m:
    Dell's sound power in, Dell's bystander sound pressure beside the result."""

    column: str
    state: str
    sound_bels: float
    free_field_dba: float
    dell_dba: int
    difference_db: float   # Dell's figure minus the formula's
    fits: bool             # within the tolerance


class ListenerResponse(CamelModel):
    listener: Listener
    room: RoomModel
    rooms: list[RoomModel]
    steps: list[ListenerStep]
    # What the two things a person can change are worth, in decibels.
    # Stepping back: from 1 m to 3 m in the chosen room. Treating the room:
    # hard to treated at the chosen distance. A second tower: always 3.0.
    step_back_gain_db: float
    treatment_gain_db: float
    second_tower_db: float
    # Dell's table against the free-field formula, every cell.
    check: list[BystanderCheck]
    check_tolerance_db: float
    # What is Dell's and what is the twin's, as sentences the page prints.
    notes: list[str] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)


# --- TI-119: the office as a heat sink. Served by /api/room; the office-day
# trace and its scripted room temperatures are untouched. ------------------------

class HeatBuild(CamelModel):
    """One server load left running in the room with the air conditioning off.
    ``watts`` is wall watts (illustrative), all of which becomes room heat."""

    id: str
    name: str
    basis: str
    watts: float
    steady_c: float
    rise_k: float                       # watts / UA
    hours_to_warm: float | None = None  # to 28 °C; None: never
    hours_to_limit: float | None = None # past 35 °C; None: never
    required_ua: float | None = None    # least W/K that holds 35 °C for ever
    over_limit: bool                    # the settled room is past 35 °C
    times_quiet: float                  # watts over the traced build's idle
    temps_c: list[float] = Field(default_factory=list)  # one per ``hours``


class HeatResponse(CamelModel):
    watts: float          # the request: the build to pick out
    ua: float             # W/K, an estimate the reader moves
    start_c: float
    limit_c: int          # Dell's continuous operating limit
    warm_c: int           # where Dell declares its warm idle sound figure
    air_volume_m3: float
    air_capacity_kj_k: float
    furniture_multiplier: float
    capacity_kj_k: float
    time_constant_hours: float
    ua_low: float         # the range of estimates the page offers
    ua_high: float
    hours: list[float]
    selected: str         # id of the build matching ``watts``
    builds: list[HeatBuild]
    # The office trace scripts 28 °C. This is the UA at which the idle build's
    # heat alone would settle there; None when the room starts that warm.
    traced_room_c: int
    traced_ua: float | None = None
    title: str
    intro: str
    notes: list[str] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)


# --- DCI-379: after six. Served by /api/evening; nothing in the office-day
# trace reads it. ----------------------------------------------------------------

class EveningCase(CamelModel):
    """One thing the server might be doing after the air conditioning stops."""

    id: str
    name: str
    basis: str
    watts: float                        # wall watts (illustrative)
    steady_rise_k: float                # watts / UA
    steady_c: float
    # Hours until the idle sound figure leaves category 1 on the twin's line
    # between Dell's two points; None: the room never gets that warm.
    hours_to_crossing: float | None = None
    hours_to_warm: float | None = None  # to the trace's 28 °C; None: never
    temp_at_trace_c: float              # after the trace's own two hours
    over_limit: bool                    # the settled room is past 35 °C
    temps_c: list[float] = Field(default_factory=list)  # one per ``hours``


class EveningBand(CamelModel):
    """The same evening with a lighter or a heavier room: the thermal mass is
    the least certain input, so every time is shown at each."""

    capacity_kj_k: float
    central: bool
    time_constant_hours: float
    idle_hours_to_crossing: float | None = None
    idle_hours_to_warm: float | None = None
    working_hours_to_crossing: float | None = None
    working_hours_to_warm: float | None = None
    # The steady heat that takes this room from start to 28 °C in the trace's
    # two hours, and what is left of it after the idle server's watts.
    heat_for_trace_w: float
    building_share_w: float
    idle_temps_c: list[float] = Field(default_factory=list)


class EveningResponse(CamelModel):
    ua: float                 # W/K, an estimate
    capacity_kj_k: float      # kJ/K, an estimate (the central one)
    start_c: float
    warm_c: int               # the trace's evening temperature
    limit_c: int              # Dell's continuous operating limit
    trace_minutes: int        # how long the trace gives the room to get there
    air_volume_m3: float
    air_capacity_kj_k: float
    time_constant_hours: float
    # Dell's two idle sound points for the trace's column, and the limit.
    column: str
    cold_point_c: float
    cold_bels: float
    warm_bels: float
    category_limit_bels: float
    # The twin's reading: the line between Dell's two points meets the limit
    # here. ``crossing_from_start_c`` is the other reading, with the cold
    # figure placed at the room's own starting temperature.
    crossing_c: float | None = None
    crossing_from_start_c: float | None = None
    heat_for_trace_w: float
    building_share_w: float
    server_rise_at_trace_k: float   # the idle server's own rise in that time
    hours: list[float]
    cases: list[EveningCase]
    band: list[EveningBand]
    title: str
    intro: str
    notes: list[str] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)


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
