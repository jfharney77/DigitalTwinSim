"""Data models for the NVIDIA DRIVE Hyperion digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, channelStates, safeControllers,
secondsWithoutASafeController, ...), so the React frontend can consume
responses directly. None of the fields here camelize ambiguously, so no
explicit aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is NVIDIA DRIVE Hyperion: a reference architecture for an
automated vehicle, made of two DRIVE AGX Thor in-vehicle computers running
DriveOS and a qualified sensor suite (14 cameras, 9 radars, 1 lidar and 12
ultrasonics in the Hyperion 10 configuration NVIDIA announced in October
2025). The twin draws it as two control channels, each a computer with its
own power feed, its own software and its own command path to the vehicle,
and follows one drive in which the channel holding authority faults at
speed. What NVIDIA publishes is the parts list, the phrase "redundant
compute, sensors, and functional safety mechanisms", a September 2026
statement that the design "supports fail-operational driving if a sensor or
compute component fails", and a safety report saying a level 3 or 4 system
must reach a minimal-risk condition after a failure. How authority moves
between the two computers is not published; the handover modelled here is
this twin's reading, and every string that describes it says so.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "camera",      # the 14 exterior cameras, as one block
    "radar",       # the 9 radars
    "lidar",       # the single lidar
    "ultrasonic",  # the 12 ultrasonic sensors (short range)
    "feed",        # one channel's power feed from the vehicle
    "compute",     # one DRIVE AGX Thor computer
    "software",    # DriveOS and the driving software on one computer
    "link",        # one channel's command path to the vehicle's actuators
    "crosscheck",  # the two channels watching each other
    "vehicle",     # steering, braking, propulsion: the vehicle maker's
]

#: The kinds that make up one control channel. A channel can hold authority
#: only while every one of its own regions is healthy.
CHANNEL_KINDS = ("feed", "compute", "software", "link")

#: The sensor kinds, and the subset that can see far enough to drive on.
SENSOR_KINDS = ("camera", "radar", "lidar", "ultrasonic")
LONG_RANGE_KINDS = ("camera", "radar", "lidar")

# Phases of the drive, in order.
DrivePhase = Literal[
    "parked",    # vehicle off
    "selftest",  # both computers boot DriveOS and test themselves
    "ready",     # two verified channels, nobody driving yet
    "engage",    # channel A takes authority; channel B shadows
    "cruise",    # 90 km/h, A driving, B computing the same drive unused
    "fault",     # A stops producing valid commands; the actuators hold
    "handover",  # B's commands are accepted; redundancy is now gone
    "mrm",       # minimal-risk manoeuvre: B slows, pulls over, stops
    "stopped",   # minimal-risk condition: stationary and secured
]

#: What one channel is doing. ``standby`` is hot: booted, verified and
#: computing a trajectory, with its commands not in use.
ChannelState = Literal["off", "selftest", "standby", "driving", "faulted"]

#: Whose commands the actuators are following. ``held`` is the handover
#: gap: the last valid command is held while nobody's new one is accepted.
Authority = Literal["none", "a", "b", "held"]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class VehicleRegion(CamelModel):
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


class VehicleAnatomy(CamelModel):
    """The architecture map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[VehicleRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class DriveState(CamelModel):
    """One stretch of the drive; pure data the renderer consumes.

    A step describes the interval that ends at ``elapsed_ms`` and lasted
    ``duration_ms``. The ledgers are cumulative through that moment."""

    step: int
    phase: DrivePhase
    label: str
    description: str
    # Region ids in the map lit during this stretch.
    active_regions: list[str]
    # Regions that have failed; the UI draws them dashed in the error colour.
    failed_regions: list[str] = Field(default_factory=list)
    # What each channel is doing, A then B.
    channel_states: list[ChannelState] = Field(min_length=2, max_length=2)
    # Whose commands the actuators follow during this stretch.
    authority: Authority
    # True while the vehicle is moving under automated control.
    automated: bool
    # Speed at the end of the stretch (illustrative).
    speed_kph: int = Field(ge=0)
    # Channels that are healthy, verified and computing right now: 0, 1 or 2.
    safe_controllers: int = Field(ge=0, le=2)
    # Illustrative milliseconds since the vehicle was switched on, and the
    # length of this stretch.
    elapsed_ms: int = Field(ge=0)
    duration_ms: int = Field(ge=0)
    # The authority ledger, cumulative. The four sum to elapsed_ms exactly.
    authority_ms_a: int = Field(ge=0)
    authority_ms_b: int = Field(ge=0)
    authority_ms_held: int = Field(ge=0)
    authority_ms_nobody: int = Field(ge=0)
    # Seconds of automated driving with no healthy, verified, computing
    # channel in the vehicle. Counted from the ledger. Exists to be zero.
    seconds_without_a_safe_controller: float = Field(ge=0)
    # Regions whose single failure would leave no channel able to drive.
    # Counted from the map. Exists to be zero.
    single_points_of_failure: int = Field(ge=0)
    # The handover gap: how long the actuators held the last valid command,
    # and how far the vehicle travelled meanwhile. Not zero, and shown.
    handover_gap_ms: int = Field(ge=0)
    handover_gap_metres: float = Field(ge=0)
    # The price of the standby: milliseconds a channel computed a drive
    # nobody used.
    shadow_ms: int = Field(ge=0)
    # UI dwell ticks; the long stage (the minimal-risk manoeuvre) gets more.
    cycle_cost: int = 1


class DriveResponse(CamelModel):
    trace: list[DriveState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The same ledger run on two designs the architecture is not: the
    # numbers the hero counter is being compared with.
    counterfactuals: list[Stat] = Field(default_factory=list)


# --- the failure scenario (future_enhancements/51) ---------------------------

# Phases of the ``both-computers-fault`` trace, in order. It starts where the
# happy path's cruise ends.
DoubleFaultPhase = Literal[
    "cruise",        # 90 km/h, A driving, B computing the same drive unused
    "fault",         # A faults; the actuators hold the last valid command
    "second-fault",  # B faults before its commands are accepted
    "fallback",      # the vehicle's own controller brakes to a stop in lane
    "stopped",       # stationary, held by the vehicle, both computers down
]

#: Whose commands the actuators follow in the failure trace. ``vehicle`` is
#: the last resort: no computer is commanding, and the vehicle's own brake
#: controller is acting on its timeout.
DoubleFaultAuthority = Literal["none", "a", "b", "held", "vehicle"]


class DoubleFaultState(DriveState):
    """One stretch of the failure trace. The same ledger as ``DriveState``
    with a fifth column, so that the five still sum to ``elapsed_ms``."""

    phase: DoubleFaultPhase  # type: ignore[assignment]
    authority: DoubleFaultAuthority  # type: ignore[assignment]
    # Cumulative milliseconds the vehicle's own controller was in charge.
    authority_ms_vehicle: int = Field(ge=0)
    # Distance covered while braking on the last-resort path.
    fallback_stop_metres: float = Field(ge=0)


class ScenarioInfo(CamelModel):
    """One trace this twin can play, as ``GET /api/scenarios`` lists it."""

    id: str
    name: str
    summary: str
    # What fails, and what must still hold while it does.
    what_fails: str = ""
    what_holds: str = ""
    # What is documented behaviour and what is this twin's reading.
    basis: str = ""
    sources: list[SourceLink] = Field(default_factory=list)


class DoubleFaultResponse(DriveResponse):
    """``GET /api/drive?scenario=both-computers-fault``."""

    trace: list[DoubleFaultState]  # type: ignore[assignment]
    scenario: ScenarioInfo


# --- the silent wrong answer (TI-038) ----------------------------------------

# Phases of the ``silent-wrong-answer`` trace. ``decide`` and ``handover``
# appear only under an arbiting rule; ``fallback`` only with none.
WrongOutputPhase = Literal[
    "cruise", "wrong-output", "disagree", "decide", "mrm", "fallback", "stopped",
]


class WrongOutputState(DoubleFaultState):
    """One stretch of the wrong-answer trace: the same five-column ledger,
    plus what a computer that keeps talking costs in sideways distance."""

    phase: WrongOutputPhase  # type: ignore[assignment]
    # Sideways drift from the intended path while the wrong command was being
    # obeyed: a t^2 / 2 with t = ``disagree_ms``. Frozen once it stops.
    command_error_mm: int = Field(ge=0)
    # How long the actuators have obeyed a command the two channels disagree on.
    disagree_ms: int = Field(ge=0)
    # The furthest the car gets from its path, counting the sideways speed it
    # still carries after the wrong command is removed.
    peak_offset_mm: int = Field(ge=0)
    # Each channel's sign of life, A then B. A wrong computer keeps its own.
    heartbeats: list[bool] = Field(min_length=2, max_length=2)
    # True once the vehicle knows which channel is the wrong one.
    fault_located: bool


class ArbitingRule(CamelModel):
    """One way of deciding which of two disagreeing computers to believe.
    All are illustrative designs; NVIDIA publishes none."""

    id: str
    name: str
    # Milliseconds from the first wrong command to a decision.
    detect_ms: int = Field(ge=0)
    how: str
    cannot_catch: str
    # True if the rule names the wrong channel; False if the only move is to
    # stop listening to both.
    locates: bool


class WrongOutputResponse(DriveResponse):
    """``GET /api/drive?scenario=silent-wrong-answer[&rule=...]``."""

    trace: list[WrongOutputState]  # type: ignore[assignment]
    scenario: ScenarioInfo
    rule: str
    rules: list[ArbitingRule]
    # Room on each side of the car in its lane, and when a constant wrong
    # command that nothing stops has used it up.
    lane_margin_mm: int
    lane_edge_ms: int
    wrong_accel_mm_s2: int


# --- what the hold costs (DCI-354) --------------------------------------------

HoldErrorKind = Literal["lateral", "headway"]


class HoldCostRow(CamelModel):
    """One manoeuvre the car might be in when the command hold begins, and
    what holding the last command costs there. Estimates throughout."""

    id: str
    manoeuvre: str
    # What the held command keeps, and what changes around it meanwhile.
    frozen: str
    # ``lateral``: millimetres off the planned line. ``headway``: millimetres
    # of the gap to the car ahead.
    error_kind: HoldErrorKind
    error_mm: float = Field(ge=0)
    at_budget_mm: float = Field(ge=0)
    # What the error is a share of: the room beside the car in its lane, or
    # the following gap.
    of_mm: int = Field(gt=0)
    share: float = Field(ge=0)
    share_at_budget: float = Field(ge=0)
    # Every input that is not the trace's, said as an estimate.
    assumption: str


class HoldCostResponse(CamelModel):
    """``GET /api/holdcost``: the trace's hold and its budget, priced."""

    speed_kph: int
    speed_mps: float
    hold_ms: int
    budget_ms: int
    headway_s: float
    headway_gap_mm: int
    lane_margin_mm: int
    rows: list[HoldCostRow]
    summary: str
    note: str
    # The cold-standby counterfactual as road, for scale.
    contrast: Stat
    sources: list[SourceLink] = Field(default_factory=list)


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to automated-driving
    # platforms; spell out the vocabulary (SoC, ASIL, DriveOS, ...) on first
    # use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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
