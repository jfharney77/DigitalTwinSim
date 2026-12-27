"""Data models for the NVIDIA Jetson AGX Thor digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, deadlinesMissed, networkHopsInLoop,
cumulativeUs, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the time and energy fields end in a unit
(``duration_us``, ``energy_uj``) and camelize cleanly to ``durationUs`` and
``energyUj``; the counterfactual fields are prefixed ``cf_`` and camelize to
``cfCumulativeUs`` and so on. The two hero counters are pinned with explicit
aliases so a change to the alias generator cannot silently rename them.

The subject is one cycle of a robot's control loop, not a power-on: sensors
in, a vision-language-action model on the module's GPU, a safety check on
the real-time CPU cores, commands out, and whatever is left of the period as
slack. The stages are a time ledger in integer microseconds that sums
exactly to the loop period. ``deadlinesMissed`` and ``networkHopsInLoop``
exist to be zero; both are computed, and the same ledger run with inference
offloaded over a wireless link (the ``cf`` fields) misses.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "sensor",      # cameras; joint encoders and the inertial unit
    "actuator",    # the joint drives and motors
    "power",       # the robot's battery; the module's power modes
    "sensorlink",  # QSFP28, 4 x 25 GbE: Holoscan Sensor Bridge cameras
    "fieldbus",    # CAN: joint state in, joint commands out
    "storage",     # M.2 NVMe: the model weights at rest
    "cooling",     # the developer kit's fan and heatsink
    "gpu",         # the Blackwell GPU: the vision-language-action model
    "vision",      # PVA, image and video engines: fixed-function ingest
    "cpu",         # 14 Arm Neoverse-V3AE cores: real-time control and checks
    "memory",      # 128 GB LPDDR5X shared by the CPU and the GPU
    "radio",       # Wi-Fi 6E: the last thing on the robot side
    "network",     # the wireless round trip, off the robot
    "offboard",    # a GPU server somewhere else
]

# One control cycle, in order. Phases never regress.
LoopPhase = Literal[
    "tick",     # the period timer fires on the real-time kernel
    "sense",    # camera frames and joint state arrive on the module
    "ingest",   # fixed-function vision engines prepare the model's inputs
    "reason",   # the vision-language backbone runs on the GPU
    "act",      # the action head denoises a chunk of joint targets
    "check",    # the real-time cores check the chunk against limits
    "actuate",  # the first targets leave on the CAN bus
    "slack",    # what is left of the period: the margin
    # The loop-overruns failure scenario's last step (scenarios.py). The
    # happy path never emits it.
    "wait",     # the cycle overran: idle until the next tick it can start on
]

# Where a region is. The renderer outlines each zone from this field, and
# ``networkHopsInLoop`` is computed from it.
Zone = Literal["robot", "carrier", "module", "radio", "offboard"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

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
    # Where the region is: the robot's body, the carrier board, the module,
    # the radio, or off the robot. The renderer outlines each zone from this
    # field and the engine computes ``networkHopsInLoop`` from it.
    tile: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class RobotAnatomy(CamelModel):
    """The robot-and-module map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[BoardRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class LoopState(CamelModel):
    """One stage of one control cycle; pure data the renderer consumes.

    Each state is a stretch ``duration_us`` long that starts at
    ``elapsed_us`` and ends at ``cumulative_us``. Times are integer
    microseconds and energy is integer microjoules (watts x microseconds),
    so the ledger closes with no tolerance.
    """

    step: int
    phase: LoopPhase
    label: str
    description: str
    # Region ids on the map lit at this step. Never a radio, network or
    # offboard region: the loop closes on the robot.
    active_regions: list[str]
    # The ledger on the robot.
    elapsed_us: int = Field(ge=0)
    duration_us: int = Field(ge=0)
    cumulative_us: int = Field(ge=0)
    # period - cumulative: the margin left when this stage ends.
    slack_us: int = Field(ge=0)
    # Hero counters. Both computed: a deadline is missed when the running
    # total passes the period; a hop is a stage that lights a network region.
    deadlines_missed: int = camel("deadlinesMissed", ge=0)
    network_hops_in_loop: int = camel("networkHopsInLoop", ge=0)
    # Module power during the stage (illustrative, inside NVIDIA's 40-130 W
    # envelope) and the energy drawn in the cycle so far.
    module_watts: int = Field(ge=0)
    energy_uj: int = Field(ge=0)
    # The same cycle with inference offloaded over a wireless link.
    cf_duration_us: int = Field(ge=0)
    cf_cumulative_us: int = Field(ge=0)
    cf_overrun_us: int = Field(ge=0)
    cf_deadlines_missed: int = Field(ge=0)
    cf_network_hops: int = Field(ge=0)
    # UI dwell ticks; the honest cost (on-board inference) gets most.
    cycle_cost: int = 1


class PowerModeRow(CamelModel):
    """The loop under a module power cap (the twin's illustrative model)."""

    cap_watts: int
    work_us: int
    fits_period: bool
    max_rate_hz: float
    source: str


class LoopArithmetic(CamelModel):
    """The numbers the trace is computed from, served so the UI can show
    the sums rather than assert them."""

    period_us: int
    rate_hz: float
    work_us: int
    slack_us: int
    onboard_inference_us: int
    remote_inference_us: int
    codec_us: int
    round_trip_us: int
    offloaded_total_us: int
    offloaded_overrun_us: int
    break_even_round_trip_us: int
    energy_per_cycle_uj: int
    average_watts: float
    envelope_min_watts: int
    envelope_max_watts: int
    actions_per_chunk: int
    power_modes: list[PowerModeRow]


class LoopResponse(CamelModel):
    trace: list[LoopState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    arithmetic: LoopArithmetic
    intro_title: str = ""
    intro: str = ""


class OverrunState(LoopState):
    """A stage of the loop-overruns failure trace: the same ledger, plus
    how far past the deadline the running total is."""

    # cumulative - period, floored at zero: time past the first deadline.
    overrun_us: int = Field(ge=0)
    # Whole periods the cycle has started on so far (1 until the deadline
    # passes, then 2): the cycle occupies this many ticks of the timer.
    periods_used: int = Field(ge=1)


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the control cycle, or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class OverrunResponse(CamelModel):
    """``GET /api/loop?scenario=loop-overruns``: the happy path's shape with
    the failure trace, the sums behind it, and which scenario it is."""

    scenario: ScenarioInfo
    trace: list[OverrunState]
    viz: Viz | None = None
    arithmetic: LoopArithmetic
    intro_title: str = ""
    intro: str = ""


class ScenarioLoopResponse(CamelModel):
    """``GET /api/loop?scenario=developer-engine``: the default response's
    shape and state type, plus which scenario it is."""

    scenario: ScenarioInfo
    trace: list[LoopState]
    viz: Viz | None = None
    arithmetic: LoopArithmetic
    intro_title: str = ""
    intro: str = ""


class SyncMissRow(CamelModel):
    """Synchronous loop: the chance one tick is missed at spread ``sigma``."""

    sigma: float
    miss_probability: float


class ChunkPlan(CamelModel):
    """Re-plan every ``h`` ticks. The age and power fields are absent when
    the plan does not run (calls overlap, or the buffer empties)."""

    h: int
    # h intervals are longer than the call, so calls do not overlap.
    feasible: bool
    # At the median time the next chunk lands after the buffer has emptied.
    runs_dry: bool
    gpu_duty: float
    underrun_probability: float
    overlap_probability: float
    delay_ticks: int | None = None
    mean_age_ms: float | None = None
    max_age_ms: float | None = None
    average_watts: float | None = None


class ChunkMode(CamelModel):
    """One inference time (a power mode, or a slower build)."""

    id: str
    label: str
    inference_ms: float
    horizon: int
    basis: str
    sync_misses: list[SyncMissRow]
    max_replan_interval: int
    plans: list[ChunkPlan]


class BufferSetup(CamelModel):
    """The dry condition under another chunk length or action rate."""

    label: str
    horizon: int
    actions_per_second: int
    max_h_maxn: int = camel("maxHMaxn")
    max_h_70w: int = camel("maxH70w")
    basis: str


class CorrelatedMisses(CamelModel):
    """Synchronous misses when the module's slow spells persist."""

    persistence: float
    miss_probability: float
    two_in_a_row_probability: float
    mean_run_ticks: float
    pairs_per_hour: float


class ChunkingResponse(CamelModel):
    """``GET /api/chunking`` (DCI-203): deadline or buffer."""

    period_ms: float
    horizon: int
    sync_limit_ms: float
    sigma: float
    # NVIDIA's printed standard deviation over its mean, 20 calls.
    sigma_from_nvidia_spread: float
    eval_default_horizon: int
    realtime_horizon: int
    intro: str
    assumptions: str
    age_note: str
    modes: list[ChunkMode]
    buffers: list[BufferSetup]
    correlation: list[CorrelatedMisses]
    sources: list[SourceLink]


class SharingBlock(CamelModel):
    """One bar on the two-tick timeline (TI-040)."""

    lane: Literal["policy", "second"]
    # policy lane: "stage" or "call"; second lane: "alone", "shared" or
    # "blocking".
    kind: Literal["stage", "call", "alone", "shared", "blocking"]
    start_us: int
    end_us: int
    # Past the first tick's deadline.
    late: bool = False


class SharingSchedule(CamelModel):
    """One way of giving a second model the GPU."""

    id: Literal["time-slice", "run-to-completion", "chunked"]
    setting: str
    call_us: int
    # What the call waits for before it starts.
    wait_us: int
    work_us: int
    missed: bool
    missed_deadlines: int
    over_us: int
    # The next three are filled for the chunked schedule only.
    horizon: int | None = None
    runs_dry: bool = False
    free_gpu_us: int | None = None
    longest_gap_us: int | None = None
    blocks: list[SharingBlock]


class PartitionRow(CamelModel):
    """Multi-Instance GPU: shown, not computed."""

    label: str
    computable: bool
    text: str


class SharingResponse(CamelModel):
    """``GET /api/sharing`` (TI-040): a second model beside the policy."""

    period_us: int
    window_us: int
    work_us: int
    slack_us: int
    call_us: int
    break_even_share_permille: int
    max_kernel_us: int
    max_share_permille: int
    max_kernel_input_us: int
    max_horizon: int
    time_slice: SharingSchedule
    run_to_completion: SharingSchedule
    chunked: SharingSchedule
    share_choices: list[SharingSchedule]
    kernel_choices: list[SharingSchedule]
    horizon_choices: list[SharingSchedule]
    partition: PartitionRow
    intro: str
    assumption: str
    limits: str
    scheduling: str
    time_slice_note: str
    run_to_completion_note: str
    chunked_note: str
    sources: list[SourceLink]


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
