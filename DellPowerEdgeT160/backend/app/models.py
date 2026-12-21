"""Data models for the PowerEdge T160 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, wallWatts, exposedSinglePoints,
...), so the React frontend can consume responses directly. Field names were
chosen so none camelizes ambiguously. If you add one that does, pin it with
``twinkit.models.camel(...)`` and check frontend/src/types.ts by hand.

The subject is the Dell PowerEdge T160: a single-socket 3U tower for a small
business or a branch office. It has one cabled power supply, one processor
and cabled drives, so there is no spare for most of what can fail. The trace
follows one year of one build at a branch office and keeps four ledgers the
whole way: the parts whose single failure stops the server, hours of
downtime, watts at the wall, and degrees of headroom under the ambient class
the box was ordered for.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "room",        # the air of the room or closet the tower breathes
    "outlet",      # one wall socket
    "storage",     # the 3.5-inch drive bays and the 2.5-inch cage
    "raid",        # the chipset SATA controller that S160 software RAID uses
    "cooling",     # one standard fan, and one optional PCIe fan
    "cpu",         # one processor under its heat sink
    "memory",      # four DDR5 UDIMM sockets
    "power",       # one cabled power supply
    "management",  # iDRAC9 and its dedicated network port
    "network",     # the two 1 GbE ports on the board
    "expansion",   # two PCIe slots
    "boot",        # the optional BOSS-N1 boot module
]

#: Everything that is part of the server. The other two kinds are the
#: building: the room's air and one wall socket.
CHASSIS_KINDS = frozenset(
    {
        "storage", "raid", "cooling", "cpu", "memory", "power", "management",
        "network", "expansion", "boot",
    }
)

# The phases of one year at a branch office, in order.
YearPhase = Literal[
    "delivered",    # on the floor of the back office, unplugged
    "standby",      # the one cord goes in: iDRAC9 wakes on standby power
    "poweron",      # power button: main rails up, the fan starts
    "post",         # self-test: memory, drives, network ports
    "idle",         # operating system up, nothing asked of it
    "workday",      # office hours (the long stage)
    "closet",       # a summer afternoon in a closed closet
    "psufail",      # the power supply fails: the server is down
    "waiting",      # waiting for the replacement part
    "repaired",     # new supply fitted, server back up
    "drivefail",    # months later, one of the two mirrored drives fails
    "driveswap",    # a planned shutdown to change the cabled drive
    "rebuild",      # the mirror rebuilds onto the new drive
    "yearend",      # the year's ledger
    # The power-cut scenario (powercut.py), not part of the year.
    "working",      # office hours, the moment before
    "cut",          # the mains fails
    "onbattery",    # a UPS battery carries the server
    "cleanshutdown",# the UPS has the server shut down in order
    "dead",         # no power, no server
    "powerreturns", # the mains is back
    "recovered",    # services back
]

ServerState = Literal["off", "standby", "running", "down"]
# "unknown": after a hard stop, where no Dell document read for this twin
# says what S160 leaves behind.
ArrayState = Literal["none", "optimal", "degraded", "rebuilding", "failed", "unknown"]
Outage = Literal["none", "unplanned", "planned"]

PsuId = Literal["300W", "500W"]
AmbientClass = Literal["A2", "A3", "A4"]
BootDevice = Literal["data-drives", "single-drive", "boss"]
RepairPolicy = Literal[
    "next-business-day", "four-hour", "spare-on-shelf", "second-server",
]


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


class Build(CamelModel):
    """One way to order and look after a T160. The engine's only input."""

    id: str
    name: str
    psu: PsuId
    ambient_class: AmbientClass
    # Drives in the 3.5-inch bays (1-3) and whether the first two are an
    # S160 software RAID 1 mirror.
    data_drives: int = Field(ge=1, le=3)
    mirrored: bool
    # Where the operating system lives: on the data drives, on one drive of
    # its own in the 2.5-inch cage, or on a BOSS-N1 mirrored pair.
    boot: BootDevice = "data-drives"
    repair: RepairPolicy = "next-business-day"


class OfficeState(CamelModel):
    """One stretch of the year; pure data the renderer consumes."""

    step: int
    phase: YearPhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    server_state: ServerState
    # Ledger 1, the hero counter: parts whose single failure stops the
    # server, computed from the build and the state of its drives on every
    # step. ``exposed`` names them. ``exposed_one_drive`` is the same count
    # for the same box bought with one drive and no RAID.
    exposed_single_points: int = Field(ge=0)
    exposed: list[str] = Field(default_factory=list)
    # The same parts as region ids, one per entry of ``exposed``, and the
    # part that fails on this step, if one does (DCI-231).
    exposed_regions: list[str] = Field(default_factory=list)
    failed_regions: list[str] = Field(default_factory=list)
    exposed_one_drive: int = Field(ge=0)
    # Ledger 2: hours the server has been unavailable so far this year.
    # The two parts sum to the total.
    downtime_hours: float = Field(ge=0)
    unplanned_downtime_hours: float = Field(ge=0)
    planned_downtime_hours: float = Field(ge=0)
    outage: Outage = "none"
    # Ledger 3: the DC load (illustrative watts; the three terms sum to
    # dc_watts), what the wall supplies for it, and that draw held for a
    # year. wall_watts = dc_watts + conversion_loss_watts.
    standby_watts: int = Field(ge=0)
    host_watts: int = Field(ge=0)
    peripheral_watts: int = Field(ge=0)
    dc_watts: int = Field(ge=0)
    wall_watts: int = Field(ge=0)
    conversion_loss_watts: int = Field(ge=0)
    # DC load as a share of the supply's rating, and the efficiency the
    # engine used there. ``efficiency_published`` is False below 20% load,
    # where Dell's table has no figure and the engine holds the 20% value.
    load_percent: float = Field(ge=0)
    efficiency_percent: float = Field(ge=0, le=100)
    efficiency_published: bool
    kwh_per_year: int = Field(ge=0)
    # Ledger 4: the limit of the ambient class the box was ordered for,
    # minus the temperature of the air it is breathing.
    room_temp_c: int
    ambient_limit_c: int
    ambient_headroom_c: int
    in_spec: bool
    # The drives in the 3.5-inch bays.
    drives_healthy: int = Field(ge=0)
    array_state: ArrayState
    # Illustrative days since delivery, and hours for the strict clock.
    elapsed_days: int = Field(ge=0)
    elapsed_hours: float = Field(ge=0)
    # UI dwell ticks; the long stages get more.
    cycle_cost: int = 1


class PsuRow(CamelModel):
    """One of the two supplies Dell lists, with Dell's efficiency targets
    and what this twin's office load costs through it."""

    id: str
    name: str
    efficiency_class: str
    rated_watts: int
    heat_btu_per_hour: int
    max_amps_low_line: float
    max_amps_high_line: float
    # Dell's efficiency targets at 115 V AC (Technical Guide, Table 27).
    target_20_percent: float
    target_50_percent: float
    target_100_percent: float
    # The twin's arithmetic on those targets, for its illustrative loads.
    idle_load_percent: float
    idle_wall_watts: int
    idle_published: bool
    work_load_percent: float
    work_wall_watts: int
    work_published: bool
    year_kwh: int
    year_kwh_is_best_case: bool


class AmbientRow(CamelModel):
    """One ASHRAE class Dell states for the T160, judged against the closet
    afternoon of the trace."""

    ambient_class: str
    min_c: int
    max_c: int
    offered_as: str
    restrictions: str
    closet_temp_c: int
    closet_headroom_c: int
    closet_in_spec: bool


class BuildRow(CamelModel):
    """The same year lived by another build. Every figure is the engine's,
    run on that build."""

    id: str
    name: str
    summary: str
    psu: str
    ambient_class: str
    storage: str
    repair: str
    exposed_single_points: int
    exposed: list[str]
    peak_exposed_single_points: int
    psu_fault_down: bool
    psu_fault_hours: float
    drive_fault_hours: float
    downtime_hours: float
    unplanned_downtime_hours: float
    planned_downtime_hours: float
    year_kwh: int
    closet_headroom_c: int
    closet_in_spec: bool
    traced: bool = False


class Constant(CamelModel):
    """A number the engine uses, with its unit and where it came from."""

    name: str
    value: float
    unit: str
    estimated: bool
    source: str


class OfficeResponse(CamelModel):
    trace: list[OfficeState]
    # The landing prose, leveled like every other block of text in the app
    # (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The build the trace follows, and the tables it is one row of.
    build: Build | None = None
    builds: list[BuildRow] = Field(default_factory=list)
    supplies: list[PsuRow] = Field(default_factory=list)
    ambient: list[AmbientRow] = Field(default_factory=list)
    constants: list[Constant] = Field(default_factory=list)
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; holds no numbers.
    viz: Viz | None = None


class LossResidual(CamelModel):
    """The fitted loss curve against one of Dell's published targets."""

    load_percent: float
    dc_watts: float
    published_percent: float
    fitted_percent: float
    # fitted minus published, in percentage points.
    gap_points: float


class LossLoad(CamelModel):
    """One of the twin's loads through one supply, both ways below 20%."""

    id: str
    name: str
    dc_watts: int
    load_percent: float
    # False below 20% load, where Dell's table is blank.
    published: bool
    hold_efficiency_percent: float
    hold_wall_watts: float
    fitted_efficiency_percent: float
    fitted_wall_watts: float


class LossCurveRow(CamelModel):
    """One supply's fitted loss curve L(P) = a + bP + cP² (DCI-369). The
    coefficients are this twin's fit to Dell's three targets, not Dell's."""

    id: str
    name: str
    efficiency_class: str
    rated_watts: int
    fixed_watts: float              # a
    proportional_percent: float     # b, as a percentage of output
    square_per_kilowatt: float      # c × 1000: watts lost per (W × kW)
    # True when the curve passes through all three targets; False when a
    # coefficient would have been negative and was held at zero.
    exact: bool
    held_at_zero: list[str] = Field(default_factory=list)
    peak_efficiency_watts: float
    residuals: list[LossResidual]
    loads: list[LossLoad]
    # Whole-watt convention, as in ``PsuRow.year_kwh``.
    year_kwh_hold: int
    year_kwh_fitted: int
    # The same year from unrounded watts.
    year_kwh_hold_unrounded: float
    year_kwh_fitted_unrounded: float


class LossCurveResponse(CamelModel):
    intro_title: str = ""
    intro: str = ""
    supplies: list[LossCurveRow]
    # What the larger supply saves in the year, each way.
    saving_kwh_hold: int
    saving_kwh_fitted: int
    saving_kwh_hold_unrounded: float
    saving_kwh_fitted_unrounded: float
    worst_gap_points: float
    notes: list[str] = Field(default_factory=list)
    constants: list[Constant] = Field(default_factory=list)


class OddsWait(CamelModel):
    """How long a fault waits under one clock, over every moment of the
    week (DCI-368). Exact figures, rounded for the wire."""

    id: str
    name: str
    mean_hours: float
    median_hours: float
    min_hours: float
    max_hours: float
    share_over_scripted_percent: float
    share_over_two_days_percent: float
    share_over_a_day_percent: float


class OddsWeekHour(CamelModel):
    hour: int
    day: str
    hour_of_day: int
    nbd_wait_hours: float
    on_site_wait_hours: float


class OddsPartRow(CamelModel):
    part: str
    failures_per_year_percent: float
    temperature_factor: float
    mean_outage_hours: float
    share_long_percent: float
    expected_hours: float


class OddsBuildRow(CamelModel):
    id: str
    name: str
    repair: str
    single_points: list[str]
    events_per_year: float
    expected_unplanned_hours: float
    expected_planned_hours: float
    long_outage_one_year_percent: float
    long_outage_five_year_percent: float
    # The chance of two or more faults in a year: the ceiling on what
    # overlapping outages, which the model leaves out, could add.
    two_or_more_events_percent: float
    # The same build's unplanned hours in the scripted year, for contrast.
    scripted_unplanned_hours: float
    traced: bool = False
    rank: int


class OddsUreRow(CamelModel):
    capacity_tb: int
    drive_class: str
    unreadable_percent: float
    per_year_percent: float


class OddsMirror(CamelModel):
    window_hours: float
    first_failures_per_year_percent: float
    second_failure_per_million: float
    second_failure_per_year_per_million: float
    default_capacity_tb: int
    unreadable: list[OddsUreRow]
    note: str


class OddsResponse(CamelModel):
    intro_title: str = ""
    intro: str = ""
    long_outage_hours: int
    scripted_wait_hours: float
    script_note: str
    rank_note: str
    waits: list[OddsWait]
    week: list[OddsWeekHour]
    parts: list[OddsPartRow]
    builds: list[OddsBuildRow]
    mirror: OddsMirror
    constants: list[Constant] = Field(default_factory=list)


class CutSummary(CamelModel):
    """The chosen power cut and how it ended."""

    cut_minutes: int
    ups_wh: int
    restart: str
    wall_watts: int
    ride_minutes: float
    outcome: str
    downtime_minutes: float


class CutRow(CamelModel):
    """One build through the two cut lengths."""

    id: str
    name: str
    ups_wh: int
    short_outcome: str
    short_downtime_hours: float
    long_outcome: str
    long_downtime_hours: float


class CutResponse(OfficeResponse):
    """``/api/office?scenario=power-cut``. A subclass so the default answer
    keeps exactly the keys it had."""

    scenario: str
    cut: CutSummary
    cut_rows: list[CutRow] = Field(default_factory=list)


class ScenarioInfo(CamelModel):
    id: str
    title: str
    summary: str
    cut_minutes_choices: list[int]
    ups_wh_choices: list[int]
    restart_choices: list[str]


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out Dell jargon (PERC, BOSS, iDRAC, ...) on first use.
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
