"""Data models for the NVIDIA GeForce NOW digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, roundTripUs, bitrateMbps, ...), so
the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counters are pinned with explicit
aliases so a change to the alias generator cannot silently rename them. The
other unit-suffixed fields were checked by hand against the TypeScript
types.

The subject is a *stream*, not a power-on: one cloud-gaming session, and
inside it one input-to-photon round trip. Every time in the round trip is an
integer number of microseconds (``*_us``), so the millisecond ledger sums
exactly with no tolerance.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    # On the device
    "display",   # the screen: where the photon leaves
    "decoder",   # the GeForce NOW app: receives, decodes, forwards input
    "ghost",     # where a gaming graphics card would be
    "input",     # mouse, keyboard, gamepad: where the click starts
    # The network: the two directions are drawn separately
    "downlink",  # encoded frames, megabits per second
    "uplink",    # input events, kilobits per second
    # In the NVIDIA data center
    "edge",      # the data-center network the rig's traffic enters and leaves by
    "encoder",   # capture and video encode
    "gpu",       # the GeForce RTX 5080-class GPU that renders the frame
    "facility",  # power and cooling for the rig
    "game",      # the processor running the game's simulation
    "storage",   # the cloud storage the game is installed on
]

# Where a region is. The renderer outlines each zone from this field, so the
# boundary the twin is about is data.
Zone = Literal["device", "network", "cloud"]

# A stream's life, in order. Phases never regress. ``input`` to ``photon``
# follow one click around the loop.
StreamPhase = Literal[
    "idle",      # the device shows a launcher; nothing in the cloud is the player's
    "connect",   # a rig is assigned in the nearest data center
    "launch",    # the game starts from cloud storage, in the cloud
    "input",     # the click leaves the device
    "render",    # the server simulates and renders the frame
    "encode",    # the frame is captured and compressed
    "downlink",  # the compressed frame crosses the network
    "decode",    # the device decodes it
    "photon",    # the display shows it: the round trip closes
    "steady",    # one second of stream on a good link
    "degrade",   # the link's capacity falls; frames arrive late
    "adapt",     # the stream lowers bitrate and resolution; the queue drains
    "starve",    # failure scenario only: no smaller picture is left to send
    "end",       # the session ends; the device holds nothing
]

SessionStatus = Literal["none", "starting", "streaming", "ended"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which side of the network the region sits on, or the network itself.
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class StackAnatomy(CamelModel):
    """The device, the network and the cloud rig, annotated.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StackRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class StreamState(CamelModel):
    """One moment of the stream's life; pure data the renderer consumes."""

    step: int
    phase: StreamPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    session_status: SessionStatus

    # ---- The stream's mode ------------------------------------------------
    stream_width: int = Field(ge=0)
    stream_height: int = Field(ge=0)
    stream_fps: int = Field(ge=0)

    # ---- The millisecond ledger, in integer microseconds -------------------
    # Each field is what the click being followed has spent in that stage so
    # far; 0 until the stage is reached. round_trip_us is their sum, exactly.
    input_us: int = Field(ge=0)
    uplink_us: int = Field(ge=0)
    render_us: int = Field(ge=0)
    encode_us: int = Field(ge=0)
    downlink_us: int = Field(ge=0)
    decode_us: int = Field(ge=0)
    display_us: int = Field(ge=0)
    round_trip_us: int = camel("roundTripUs", ge=0)
    # uplink_us + downlink_us: the part of the budget the network spent.
    network_us: int = Field(ge=0)
    # The part of downlink_us spent waiting in a queue at the bottleneck.
    queue_delay_us: int = Field(ge=0)

    # ---- The bit ledger -----------------------------------------------------
    # Uncompressed pixels per second at 24 bits per pixel, computed from the
    # mode; the encoded stream; and their quotient.
    raw_mbps: float = Field(ge=0)
    bitrate_mbps: float = Field(ge=0)
    compression_ratio: float = Field(ge=0)
    # What the path between the data center and the device can carry.
    link_capacity_mbps: float = Field(ge=0)
    input_up_kbps: float = Field(ge=0)

    # ---- Frames against the deadline ---------------------------------------
    frames_sent: int = Field(ge=0)
    # Hero counter: frames that reached the device after their deadline.
    # Computed by the engine's queue model, cumulative.
    frames_past_deadline: int = camel("framesPastDeadline", ge=0)
    # Failure scenario only: frames the sender did not send because they
    # would have been late and it had no smaller picture to step down to.
    # Zero on every step of the happy path.
    frames_dropped: int = Field(default=0, ge=0)

    # ---- What never reaches the device --------------------------------------
    # Hero counter: gigabytes of game on the device. Computed by the data
    # ledger, and zero on every step.
    game_data_on_device_gb: float = camel("gameDataOnDeviceGb", ge=0)
    game_data_in_cloud_gb: float = Field(ge=0)
    # Hero counter: watts of game rendering drawn at the device. Computed by
    # the power ledger from where each component is drawn on the map.
    render_watts_at_device: float = camel("renderWattsAtDevice", ge=0)
    # The other column. Illustrative; NVIDIA publishes no per-session figure.
    cloud_watts: float = Field(ge=0)
    # The picture on screen, held in the device's volatile memory.
    device_frame_mb: float = Field(ge=0)

    # UI dwell ticks; the downlink gets the most.
    cycle_cost: int = 1


class Arithmetic(CamelModel):
    """The numbers the trace is computed from, and its counterfactuals."""

    # The same click on a local gaming PC: the four streaming stages removed.
    local_round_trip_us: int
    # That round trip stage by stage (engine.local_ledger), keyed by the
    # engine's stage names; the removed stages are present and zero. The map's
    # time ring draws the local machine's lap from it (DCI-136).
    local_ledger_us: dict[str, int]
    # The same click at NVIDIA's stated limit of 80 ms of network latency.
    round_trip_at_limit_us: int
    network_limit_us: int
    # What the degraded second would have cost with no adaptation.
    late_frames_without_adapting: int
    stall_without_adapting_us: int
    slack_us: int
    reaction_frames: int
    bits_per_pixel_raw: int


class Scenario(CamelModel):
    """One selectable trace. ``sources`` back the failure's behaviour."""

    id: str
    name: str
    summary: str
    # Page prose that belongs to the scenario, leveled like the step text.
    intro_title: str = ""
    intro: str = ""
    # What is documented and what is this twin's reading.
    basis: str = ""
    phases: list[str]
    sources: list[SourceLink] = Field(default_factory=list)


class StreamResponse(CamelModel):
    trace: list[StreamState]
    # Which scenario this trace is; "healthy" is the original happy path.
    scenario: str = "healthy"
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    arithmetic: Arithmetic
    intro_title: str = ""
    intro: str = ""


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


# ---- The jitter buffer sized from the path (DCI-140, app/jitter.py) ----------

PathId = Literal["none", "wired", "wifi-busy"]


class JitterState(StreamState):
    """A stream step with the path's jitter applied. The happy path's fields
    are unchanged in meaning; three are added."""

    # The path's mean arrival jitter (exponential tail). Estimate.
    jitter_mean_us: int = Field(ge=0)
    # The receiver's buffer: the slack every frame is held to.
    jitter_buffer_us: int = Field(ge=0)
    # Expected frames late from jitter alone, cumulative: frames the queue
    # model put inside the slack that a jitter draw still pushes past it.
    # framesPastDeadline is not included.
    expected_late_frames: float = Field(ge=0)


class JitterPath(CamelModel):
    id: PathId
    name: str
    mean_jitter_us: int
    # The buffer this path is given: slack_for(target, mean, fps).
    slack_us: int
    slack_frames: int
    # What the buffer adds to the display stage over today's 16 ms.
    extra_display_us: int
    late_per_frame_at_today: float
    basis: str


class JitterRow(CamelModel):
    """One row of the sizing table, at the twin's healthy queue (q = 0)."""

    mean_jitter_us: int
    # Today's 16 ms slack: per-frame probability, late frames per second at
    # 120 fps, and the seconds between late frames.
    late_per_frame_at_today: float
    late_per_second_at_today: float
    seconds_between_late_at_today: float
    # The slack for the late-frame target, before and after rounding up.
    slack_exact_us: int
    frames_120: int
    slack_120_us: int
    frames_360: int
    slack_360_us: int
    # The same mean jitter with a lognormal tail (sigma below): a heavier
    # tail needs a larger buffer. Estimate, to show the exponential is the
    # optimistic case.
    slack_lognormal_us: int


class DegradeTerm(CamelModel):
    """The degrade step's reaction window at today's 16 ms slack."""

    mean_jitter_us: int
    # Queue wait before each frame of the window, in microseconds.
    queue_waits_us: list[int]
    queue_late: int
    expected_from_jitter: float


class AdaptivePoint(CamelModel):
    frame: int
    true_mean_us: int
    estimate_us: int
    slack_frames: int
    slack_us: int


class JitterResponse(CamelModel):
    path: PathId
    target: float
    fps: int
    today_slack_us: int
    paths: list[JitterPath]
    table: list[JitterRow]
    lognormal_sigma: float
    degrade_window: list[DegradeTerm]
    # The online estimator on a seeded series that steps from 2 to 6 ms.
    adaptive: list[AdaptivePoint]
    adaptive_alpha: float
    adaptive_hold_frames: int
    note: str
    # The happy path run with this path's buffer and jitter.
    trace: list[JitterState]
    arithmetic: Arithmetic


# ---- The month's data against a cap (TI-073, app/datacap.py) -----------------


class DataCapRung(CamelModel):
    id: str
    label: str
    width: int
    height: int
    fps: int
    # The twin's stream bitrate for this rung. Illustrative.
    bitrate_mbps: float
    gb_per_hour: float
    month_gb: float
    # The month plus the household's other use.
    total_gb: float
    hours_to_cap: float
    fits_cap: bool
    # The connection NVIDIA asks for at this mode, and the data the month
    # would be if the stream used all of it. None where NVIDIA lists none.
    required_mbps: int | None
    required_gb_per_hour: float | None
    required_month_gb: float | None


class DataCapResponse(CamelModel):
    hours: float
    cap_gb: float
    other_gb: float
    allowance_hours: int
    rollover_hours: int
    rows: list[DataCapRung]
    # The best rung whose month fits under the cap, or None.
    binding: str | None
    note: str
    sources: list[SourceLink]


# ---- The rate controller on a path that changes (DCI-308, app/ratecontrol.py) --


ClimbKind = Literal["none", "bound", "ratio", "jump"]


class PathModel(CamelModel):
    """The two-state path the frontier is run on. Seeded, so repeatable."""

    capacity_good_bps: int
    capacity_bad_bps: int
    mean_good_s: float
    mean_bad_s: float
    # Estimates: nothing published gives either.
    jitter_sigma_us: int
    feedback_lag_us: int
    path_seed: int
    jitter_seed: int
    seconds: int


class RateController(CamelModel):
    """The controller's settings. Every one is an estimate or a choice."""

    threshold_us: int
    backoff_pct: int
    feedback_lag_us: int
    lag_frames: int
    dwell_us: int
    dwell_frames: int
    quiet_us: int
    margin_pct: int
    rate_max_bps: int
    rate_floor_bps: int
    rate_quantum_bps: int
    # (slack - threshold) / ((lag + 2) frame intervals), parts per million:
    # the largest overshoot of the capacity a step may make with no late frame.
    bound_ppm: int
    # What one step adds: margin x bound.
    step_ppm: int


class TwinToday(CamelModel):
    """The trace's scripted reaction, from the engine's own queue."""

    reaction_frames: int
    late_before_reacting: int
    late: int
    # The longest queue wait: the frame after the last at the old rate.
    peak_us: int
    # The same 38 from the controller, if its feedback took this long.
    equivalent_lag_frames: int
    equivalent_lag_us: int
    late_at_equivalent_lag: int


class OnsetRow(CamelModel):
    """42 Mbit/s meets the 24 Mbit/s path with an empty queue."""

    threshold_us: int
    backoff_pct: int
    feedback_lag_us: int
    first_over_frame: int
    last_old_frame: int
    late_rising: int
    late_draining: int
    late: int  # the closed form
    late_simulated: int  # the frame loop
    peak_us: int
    new_rate_bps: int


class FalseAlarmRow(CamelModel):
    """False triggers a second on an idle queue, one report a frame."""

    threshold_us: int
    gaussian_per_second: float
    # The same 2 ms read as the mean of an exponential tail (jitter.py's
    # model): far more often, and the rate if three reports in a row must
    # be over.
    exponential_per_second: float
    exponential_three_in_a_row_per_second: float


class ClimbPolicy(CamelModel):
    id: str
    name: str
    kind: ClimbKind
    step_pct: int
    quiet: bool
    dwell_us: int


class ClimbRow(CamelModel):
    """Ten seconds on a path that stays at 24 Mbit/s, from 18."""

    policy: str
    feedback_lag_us: int
    late: int
    mean_rate_bps: int
    peak_us: int


class RecoveryRow(CamelModel):
    """The first second on a path that is back at 100 Mbit/s, from 18."""

    policy: str
    late: int
    mean_rate_bps: int
    frames_to_top: int | None


class MarginRow(CamelModel):
    feedback_lag_us: int
    lag_frames: int
    dwell_frames: int
    bound_ppm: int
    # The catalog spec's bound, (slack - threshold) / lag, with no frames.
    spec_bound_ppm: int
    # The largest margin the argument in spec_ratecontrol.md proves safe.
    safe_margin: float


class SweepResult(CamelModel):
    """Late frames summed over start rates, lags and capacities, jitter off."""

    rule: str
    margin_pct: int
    cases: int
    late: int
    worst: int


class FrontierPoint(CamelModel):
    threshold_us: int
    backoff_pct: int
    margin_pct: int
    dwell_us: int
    late_per_minute: float
    mean_rate_bps: int
    backoffs: int
    pareto: bool


class ProbeCost(CamelModel):
    """Jumping back on a timer against climbing. The weight is a choice."""

    bad_spell_s: float
    late_per_probe: int
    weight: float
    period_s: float
    cost_per_spell: float
    climb_cost_per_spell: float


class LadderSegment(CamelModel):
    frame: int
    capacity_bps: int


class LadderChange(CamelModel):
    frame: int  # the last frame sent at the old rate
    rate_bps: int
    event: Literal["start", "backoff", "step"]


class LadderRun(CamelModel):
    """The drop and the recovery, jitter off, at the default settings. The
    page reruns the same loop for the reader's settings (ratecontrol.ts)."""

    frames: int
    start_rate_bps: int
    capacity: list[LadderSegment]
    changes: list[LadderChange]
    late_frames: list[int]
    late: int
    mean_rate_bps: int
    peak_us: int


class RateControlResponse(CamelModel):
    fps: int
    slack_us: int
    controller: RateController
    path: PathModel
    twin_today: TwinToday
    onset: list[OnsetRow]
    false_alarms: list[FalseAlarmRow]
    policies: list[ClimbPolicy]
    climb: list[ClimbRow]
    recovery: list[RecoveryRow]
    margins: list[MarginRow]
    sweeps: list[SweepResult]
    frontier: list[FrontierPoint]
    probe: ProbeCost
    ladder: LadderRun
    # What the reader may set.
    thresholds_us: list[int]
    backoffs_pct: list[int]
    lags_us: list[int]
    note: str
    basis: str
    # A published delay-based controller, for scale. Not NVIDIA's.
    sources: list[SourceLink] = Field(default_factory=list)
