"""Data models for the NVIDIA IGX digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, glassToGlassMs, stopLatencyMs,
safetyActionsDependingOnAiStack, ...), so the React frontend can consume
responses directly. None of the fields here camelize ambiguously, so no
explicit aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is NVIDIA IGX, the industrial and medical edge computer, in its
current generation, IGX Thor (the IGX T7000 board kit is the one drawn). What
separates it from an ordinary edge AI box is that the part which stops the
machine is not the part which runs the AI. The anatomy therefore carries, as
data, a small dependency graph (``links``) and the safety reactions
(``safety_actions``) that run over it, and the engine computes its hero
counter from that graph.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "sensor",    # the camera or endoscope: where the first glass is
    "ingest",    # Holoscan Sensor Bridge: sensor data onto Ethernet
    "network",   # ConnectX-7: the frame's way into GPU memory
    "cpu",       # the Thor SoC's CPU complex (CCPLEX), where the application runs
    "gpu",       # the Thor SoC's integrated Blackwell GPU
    "memory",    # 128 GB of LPDDR5X shared by the CPU complex and the GPU
    "dgpu",      # the discrete RTX PRO card that renders and drives the display
    "display",   # the monitor: where the second glass is
    "fsi",       # the Functional Safety Island: on the SoC die, outside the compute domain
    "smcu",      # the safety microcontroller on the carrier board
    "safetyio",  # the safe-stop output the safety MCU drives
    "actuator",  # the machine being stopped
    "bmc",       # the board management controller: management, not safety
    "power",     # the board's power input and rails
]

#: The kinds that make up the AI stack: the processors and memory the Holoscan
#: application and its models run on. The hero counter asks whether any
#: safety action needs one of these to be healthy.
AI_STACK_KINDS = frozenset({"cpu", "gpu", "memory", "dgpu"})

#: The kinds a frame passes through between the two pieces of glass.
FRAME_PATH_KINDS = frozenset(
    {"sensor", "ingest", "network", "cpu", "gpu", "memory", "dgpu", "display"}
)

#: The kinds that make up the safety chain on the board.
SAFETY_KINDS = frozenset({"fsi", "smcu", "safetyio"})

#: The kinds that are part of the Thor system-on-chip die.
SOC_KINDS = frozenset({"cpu", "gpu", "fsi"})

# Phases, in order. One frame is followed from the sensor's glass to the
# display's glass; on the next frame the AI path hangs, and the trace follows
# the safety path instead.
FramePhase = Literal[
    "idle",        # powered, application running, safety chain armed
    "capture",     # the sensor exposes and reads out a frame
    "ingest",      # the frame crosses Ethernet into GPU memory
    "preprocess",  # Holoscan operators prepare the frame for the model
    "infer",       # the model runs
    "render",      # the overlay is drawn over the frame
    "display",     # scan-out: the frame reaches the second glass
    "hang",        # the next frame stalls: the AI stack stops answering
    "detect",      # the heartbeat window runs out (the long stage)
    "stop",        # the safety island decides, the safety MCU drives the output
    "safe",        # the drive has removed torque; the AI stack is still hung
]

LinkKind = Literal[
    "frame",     # source hands the frame to target
    "requires",  # source cannot do its job unless target is healthy
    "monitors",  # source watches target and acts when target goes quiet
    "manages",   # source can reset, flash or observe target; nothing waits on it
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class BoardRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class Link(CamelModel):
    """One edge of the dependency graph the hero counter is computed from."""

    source: str
    target: str
    kind: LinkKind
    label: str = ""


class SafetyAction(CamelModel):
    """A reaction that ends with the machine stopped.

    ``path`` lists, in order, the regions the reaction passes through, from
    the part that decides to the output that acts."""

    id: str
    label: str
    trigger: str
    path: list[str]
    description: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class BoardAnatomy(CamelModel):
    """The block map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    links: list[Link] = Field(default_factory=list)
    safety_actions: list[SafetyAction] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class MachineSpec(CamelModel):
    """The machine behind the stop output, as data. Every figure is an
    estimate (``app/motion.py``)."""

    id: str
    name: str
    axis: Literal["horizontal", "vertical"]
    stop_type: Literal["sto-coast", "sto-brake", "ss1"]
    speed_mm_s: int = Field(ge=0)
    # Net deceleration: friction (coast), the brake, or the drive's ramp.
    decel_mm_s2: int = Field(gt=0)
    # Time from torque off until the holding brake bites (``sto-brake``).
    brake_delay_ms: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _no_coasting_lift(self) -> "MachineSpec":
        if self.axis == "vertical" and self.stop_type == "sto-coast":
            raise ValueError(
                "a vertical axis cannot coast to a stop: with torque off and "
                "no brake, gravity keeps it moving"
            )
        return self


class SpeedPoint(CamelModel):
    ms: int
    speed_mm_s: int


class MachineMotion(CamelModel):
    """A machine's mechanical stage. Times are milliseconds since the fault."""

    machine: MachineSpec
    # When the drive acts on the stop signal: the stop ledger's total.
    signal_ms: int
    torque_removed_ms: int
    standstill_ms: int
    # standstill_ms - signal_ms: what the stop ledger does not count.
    stopping_ms: int
    # Distance travelled during the mechanical stage.
    coast_mm: int
    # Speed against time, straight lines between the points.
    curve: list[SpeedPoint]


class MachinesResponse(CamelModel):
    """``GET /api/machines``."""

    default_id: str
    machines: list[MachineMotion]
    note: str
    sources: list["SourceLink"] = Field(default_factory=list)


class FrameState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: FramePhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # Regions that have stopped answering (drawn dashed in the error colour).
    hung_regions: list[str] = Field(default_factory=list)
    # Illustrative milliseconds this step's stage takes.
    stage_ms: int = Field(ge=0)
    # Running glass-to-glass latency of the frame in flight: the sum of the
    # stages it has passed. Equals the frame ledger's total at ``display``.
    glass_to_glass_ms: int = Field(ge=0)
    # Frames that have reached the display.
    frames_displayed: int = Field(ge=0)
    # False from the moment the AI stack stops answering.
    ai_path_alive: bool
    # Heartbeats the safety island has waited for and not received.
    heartbeats_missed: int = Field(ge=0)
    # Milliseconds since the AI stack hung: 0 before the hang, then the
    # running sum of the stop ledger.
    stop_latency_ms: int = Field(ge=0)
    # True once the safety MCU is driving the safe-stop output. Computed from
    # the dependency graph and the set of hung regions, never typed in.
    safe_stop_asserted: bool
    # True while the machine is in motion. Removing torque does not end it.
    machine_moving: bool
    # Set on the step where the drive acts on the stop, None before: when
    # torque is removed and when the mass is at rest (both ms since the
    # fault), and the distance travelled between the drive acting and rest.
    torque_removed_ms: int | None = None
    standstill_ms: int | None = None
    coast_mm: int | None = None
    # Safety actions whose path needs a part of the AI stack to be healthy.
    # Exists to be zero; computed from the anatomy's graph on every step.
    safety_actions_depending_on_ai_stack: int = Field(ge=0)
    # Illustrative milliseconds since the trace began.
    elapsed_ms: int
    # UI dwell ticks; the long stage (the heartbeat window) gets more.
    cycle_cost: int = 1


class LedgerLine(CamelModel):
    """One line of a time ledger: a stage and its illustrative milliseconds."""

    id: str
    label: str
    ms: int
    phase: FramePhase


class FrameResponse(CamelModel):
    trace: list[FrameState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # The two ledgers the trace is computed from. Each sums exactly to the
    # total the trace reports.
    frame_ledger: list[LedgerLine] = Field(default_factory=list)
    stop_ledger: list[LedgerLine] = Field(default_factory=list)
    # The default machine's mechanical stage after the stop ledger.
    motion: MachineMotion | None = None
    # The landing page's prose, leveled like every other block of text in the
    # app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


# --- the failure scenario (future_enhancements/51) ---------------------------

# Phases of the ``safety-mcu-heartbeat-lost`` trace, in order. The AI stack
# is healthy on every one of them.
SilentPhase = Literal[
    "running",  # a frame on the display, the safety chain armed
    "silent",   # the safety MCU stops; its first permit refresh is missed
    "lapse",    # the window runs out and the run permit lapses
    "safe",     # the drive removes torque: the machine is stopped
    "display",  # the frame in flight reaches the display anyway
]


class SilentState(FrameState):
    """One step of the failure trace: the same fields as ``FrameState`` plus
    the run permit the safety MCU has to keep refreshing."""

    phase: SilentPhase  # type: ignore[assignment]
    # False from the moment the safety MCU stops.
    smcu_alive: bool
    # Refreshes of the run permit that were due and did not arrive.
    permit_refreshes_missed: int = Field(ge=0)
    # True while the stop output still carries a fresh run permit. Computed
    # from the dependency graph and the set of parts that have stopped.
    run_permit_held: bool


class SilentLedgerLine(CamelModel):
    """One line of the scenario's stop ledger."""

    id: str
    label: str
    ms: int
    phase: SilentPhase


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


class SilentResponse(CamelModel):
    """``GET /api/frame?scenario=safety-mcu-heartbeat-lost``."""

    scenario: ScenarioInfo
    trace: list[SilentState]
    viz: Viz | None = None
    frame_ledger: list[LedgerLine] = Field(default_factory=list)
    stop_ledger: list[SilentLedgerLine] = Field(default_factory=list)
    motion: MachineMotion | None = None
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out NVIDIA and functional-safety jargon on first use.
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


# --- The heartbeat window sized from both sides (DCI-149, app/heartbeat.py) ---


class HeartbeatEval(CamelModel):
    """One heartbeat setting priced both ways."""

    label: str = ""
    # "independent", "pauses" or "empirical": the lateness model used.
    model: str
    period_ms: float
    beats: int
    window_ms: float
    # Time from the hang to the trip: a hang just before a beat was due
    # (best) and just after one (worst).
    detect_best_ms: float
    detect_worst_ms: float
    # The stop ledger with this window: window + decide + output + actuate.
    # It ends when torque is removed.
    stop_latency_ms: float
    # stop_latency_ms plus the machine's stopping time: the T of the distance.
    standstill_ms: float
    # K * T in the style of ISO 13855, K = 2,000 mm/s (estimate).
    distance_mm: float
    false_stops_per_year: float
    beats_per_second: float


class HeartbeatPlanRow(CamelModel):
    label: str
    periods_ms: list[float]
    pick: HeartbeatEval


class HeartbeatResponse(CamelModel):
    """``GET /api/heartbeat``: the reader's setting, the planner's picks, and
    the comparison table. The frame trace is unchanged."""

    window_mode: str
    model: str
    target_per_year: float
    q: float
    pause_rate_per_s: float
    pause_mean_ms: float
    histogram: list[list[float]]
    histogram_hours: float
    k_mm_per_s: float
    # The machine's stopping time added after torque removal (app/motion.py).
    stopping_ms: float
    chosen: HeartbeatEval
    today: HeartbeatEval
    plan: list[HeartbeatEval]
    # The stop ledger the panel draws: today's under "fixed", the planner's
    # first pick's under "planned".
    stop_ledger: list[LedgerLine]
    # stopLatencyMs at the trace's detect, stop and safe steps under that
    # ledger (cumulative, as in the trace).
    stop_ms_by_step: list[float]
    table: list[HeartbeatPlanRow]
    note: str
