"""Data models for the NVIDIA G-SYNC variable-refresh digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, tornFrames, msWaitedForRefresh,
fixedTearing, fixedVsync, ...), so the React frontend can consume responses
directly.

Alias gotcha (see CLAUDE.md): no field name here carries an embedded digit or
acronym the generator would mangle, but the two hero counters are pinned with
an explicit ``camel(...)`` anyway so a change to the generator cannot silently
rename them.

The subject is a stretch of frames, not a power-on. A graphics processor
(GPU) finishes frames at uneven moments. A fixed-refresh display scans out on
its own clock, so a frame that finishes mid-scan either tears (it is shown at
once) or waits for the next refresh. With variable refresh the display starts
its scan when the frame arrives. The two hero counters, ``tornFrames`` and
``msWaitedForRefresh``, count what happened to frames that arrived inside the
panel's refresh range on the variable-refresh path. They exist to be zero.

All time is kept in integer *ticks* of 1/72,000 of a second, because 72,000 is
divisible by every refresh rate the twin uses (360, 240, 144, 120, 90, 60 and
48 Hz), so every refresh period is a whole number of ticks and the time
ledgers close with no rounding. Millisecond fields are those ticks divided
by 72, for reading.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "render",     # the game and the GPU rendering it: frames finish when they finish
    "buffer",     # the front and back frame buffers, and the flip between them
    "timing",     # the GPU's display output: the one place a scan-out is started
    "policy",     # driver settings: G-SYNC on, V-SYNC above the ceiling, frame cap
    "link",       # the cable: DisplayPort or HDMI carrying pixels and blanking
    "scaler",     # the monitor's scaler, which now carries the G-SYNC logic
    "history",    # the dedicated G-SYNC module of 2013, drawn where it used to sit
    "tcon",       # timing controller and drivers: writes the frame into the panel
    "panel",      # the liquid-crystal panel itself
    "backlight",  # the segmented backlight that G-SYNC Pulsar strobes
]

# The stretch of play, in order. Phases never regress.
FramePhase = Literal[
    "idle",     # the desktop: nothing is being rendered yet
    "matched",  # frames that happen to take exactly two refreshes each
    "uneven",   # uneven frame times inside the panel's refresh range
    "low",      # frames slower than the panel's minimum refresh
    "ceiling",  # frames faster than the panel's maximum refresh
    "pulsar",   # in range again, with the backlight strobing per frame
    # The below-the-floor failure scenario's own steps (scenarios.py). The
    # happy path never emits them.
    "falling",   # frame rate sliding towards the floor, still inside the range
    "crossing",  # the first frames under the floor: the guess is not settled
    "held",      # held at 30 frames a second: one repeat scan for each frame
    "deep",      # held at 15 frames a second: three repeat scans for each
    # The blur-cliff scenario only (``app/scenarios.py``).
    "sharp", "straddle", "smeared",
]

# Where a frame's render time falls against the panel's refresh range.
Band = Literal["in", "below", "above"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ChainRegion(CamelModel):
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


class ChainAnatomy(CamelModel):
    """The signal chain, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChainRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PathTotals(CamelModel):
    """One way of presenting the frames, totalled up to the end of a step.

    ``elapsed_ticks == render_ticks + wait_ticks`` exactly: every tick of this
    path's time was spent either rendering a frame or holding a finished frame
    back for the display.
    """

    frames: int
    # Frames that were switched in while a scan was under way.
    torn_frames: int
    # Time finished frames spent waiting for the display, in ticks and ms.
    wait_ticks: int
    ms_waited: float
    render_ticks: int
    elapsed_ticks: int
    elapsed_ms: float
    # Scans the display started, and how many of them re-showed an old frame.
    # None on the tearing path, where a scan can show parts of two frames.
    scans: int | None = None
    repeat_scans: int | None = None
    # This step only.
    step_torn_frames: int
    step_wait_ticks: int
    step_ms_waited: float
    step_worst_wait_ms: float


class FrameRecord(CamelModel):
    """One frame, as each of the three presentations treated it."""

    index: int
    render_ticks: int
    render_ms: float
    band: Band
    # Fixed refresh, V-SYNC off: how far down the screen the scan had got
    # when this frame was switched in (0 to 1), or None if it landed exactly
    # on a refresh and did not tear.
    tear_fraction: float | None
    # Fixed refresh, V-SYNC on: how long the finished frame waited.
    vsync_wait_ticks: int
    # Variable refresh: wait, re-scans of the previous frame before this one
    # arrived, the interval since the previous new frame, and whether the
    # backlight pulsed for it.
    variable_wait_ticks: int
    variable_repeats: int
    variable_interval_ticks: int
    strobed: bool
    # Persistence blur at the illustrative pan speed (app/blur.py): as shown
    # (quartered when strobed), and the same frame without strobing.
    blur_px: float = camel("blurPx")
    held_blur_px: float = camel("heldBlurPx")


class FramesState(CamelModel):
    """One batch of frames; pure data the renderer consumes.

    Each state covers ``step_frames`` consecutive frames. The same frames, with
    the same render times, are presented three ways by one model: on a fixed
    refresh with V-SYNC off, on a fixed refresh with V-SYNC on, and with
    variable refresh. Cumulative fields are totals at the end of the step.
    """

    step: int
    phase: FramePhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]

    frames_rendered: int
    step_frames: int
    step_slowest_fps: float
    step_fastest_fps: float
    # Every frame is in exactly one band; the three sum to frames_rendered.
    frames_in_range: int
    frames_below_range: int
    frames_above_range: int

    # Mean persistence blur over this step's frames, pixels; 0 with no frames.
    blur_px: float = camel("blurPx")
    held_blur_px: float = camel("heldBlurPx")

    # The hero counters: what the variable-refresh path did to frames that
    # arrived inside the panel's range. Constrained to zero so a nonzero
    # value cannot be constructed; the engine computes them from the run.
    torn_frames: int = camel("tornFrames", ge=0, le=0)
    ms_waited_for_refresh: float = camel("msWaitedForRefresh", ge=0, le=0)

    # The three presentations of the same frames.
    fixed_tearing: PathTotals
    fixed_vsync: PathTotals
    variable: PathTotals

    # The edges of the range, on the variable-refresh path.
    repeated_scans: int
    repeat_collisions: int
    ms_waited_outside_range: float
    # The same run with V-SYNC off above the ceiling: tears instead of waits.
    torn_frames_if_ceiling_tears: int

    # G-SYNC Pulsar: the backlight pulses once per frame for a quarter of the
    # frame time, while the frame rate is at least 90 a second.
    pulsar_enabled: bool
    strobed_scans: int
    strobed_ticks: int
    backlight_on_ticks: int

    frames: list[FrameRecord]

    # Variable-refresh path clock at the end of the step, and the step's span.
    elapsed_ms: float
    duration_ms: float
    # UI dwell ticks; the below-range step gets the most.
    cycle_cost: int = 1


class FixedRefreshRow(CamelModel):
    """The whole frame list on a fixed-refresh display at ``refresh_hz``."""

    refresh_hz: int
    period_ms: float
    torn_frames: int
    ms_waited: float
    worst_wait_ms: float


class BlurModel(CamelModel):
    """``GET /api/blur``: what the smear strip is drawing."""

    speed_px_per_s: int = camel("speedPxPerS")
    formula: str
    title: str
    note: str
    limits: str


class OverdriveFrame(CamelModel):
    """One frame's pixel step under one overdrive policy (app/overdrive.py)."""

    index: int
    # Scan start to the next scan start: how long the drive really acts.
    hold_ms: float
    # The hold the drive was chosen for; None with overdrive off.
    expected_hold_ms: float | None
    # Drive value as a fraction of the panel's range, after clipping.
    drive: float
    clipped: bool
    # Signed, percent of the step: positive overshot, negative fell short.
    error_percent: float


class OverdrivePolicyRun(CamelModel):
    policy: Literal["off", "fixed", "variable"]
    label: str
    # The error of largest size over the run, keeping its sign.
    worst_percent: float
    worst_frame: int | None
    # Every frame that another scan follows (all but the last).
    frames: list[OverdriveFrame]


class OverdriveModel(CamelModel):
    """``GET /api/overdrive``: what the overdrive strip draws."""

    tau_ms: float
    transition: Literal["mid", "full"]
    start_level: float
    target_level: float
    tuned_hold_ms: float
    policies: list[OverdrivePolicyRun]
    title: str
    note: str
    limits: str
    sources: list[SourceLink]


class FramesResponse(CamelModel):
    trace: list[FramesState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    ticks_per_second: int
    max_refresh_hz: int
    min_refresh_hz: int
    pulsar_min_hz: int
    scan_ticks: int
    hold_ticks: int
    pulse_duty_percent: int
    fixed_refresh_table: list[FixedRefreshRow]
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the stretch of play, or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class ScenarioFramesResponse(FramesResponse):
    """``GET /api/frames?scenario=<id>``: the same shape as the happy path,
    plus which scenario it is. The happy-path response does not carry the
    field, so it stays byte-identical."""

    scenario: ScenarioInfo


# --- the lab inputs (future_enhancements/27) ---------------------------------

#: Refresh rates a reader may give the panel. Each divides the engine's
#: 72,000 ticks a second, so every period is a whole number of ticks.
MIN_HZ_CHOICES = (24, 25, 30, 36, 40, 45, 48, 50, 60, 72, 75, 80, 90)
MAX_HZ_CHOICES = (120, 144, 150, 180, 200, 240, 250, 288, 300, 360, 480)
CAP_FPS_CHOICES = (0, 60, 90, 120, 144, 150, 180, 200, 240, 250, 288, 300, 360, 480)


MinHz = Literal[24, 25, 30, 36, 40, 45, 48, 50, 60, 72, 75, 80, 90]
MaxHz = Literal[120, 144, 150, 180, 200, 240, 250, 288, 300, 360, 480]
CapFps = Literal[0, 60, 90, 120, 144, 150, 180, 200, 240, 250, 288, 300, 360, 480]


class Scenario(CamelModel):
    """What a reader sets: the panel's variable-refresh range, an optional
    frame-rate cap, and how many frames of each kind the GPU produces.

    The defaults are the trace's own panel and its own 68 frames. Each frame
    count takes that many from the start of the engine's list of that kind.
    A cap of 0 means no cap.
    """

    min_refresh_hz: MinHz = 48
    max_refresh_hz: MaxHz = 360
    frame_cap_fps: CapFps = 0
    matched_frames: int = Field(12, ge=0, le=12)
    uneven_frames: int = Field(16, ge=0, le=16)
    low_frames: int = Field(8, ge=0, le=8)
    fast_frames: int = Field(16, ge=0, le=16)
    pulsar_frames: int = Field(16, ge=0, le=16)


class RunSummary(CamelModel):
    """A reader's run, totalled on the variable-refresh path. The labs grade
    these and the trace's last step, nothing else."""

    frames: int
    frames_in_range: int
    frames_below_range: int
    frames_above_range: int
    repeated_scans: int
    repeat_collisions: int
    ms_waited_outside_range: float
    worst_wait_ms: float
    strobed_frames: int
    elapsed_ms: float
    # Frames shown per second of the run on the variable-refresh path.
    frames_per_second: float
    # The same frames on a fixed refresh at the panel's maximum rate.
    fixed_torn_frames: int
    fixed_ms_waited: float
    # The fastest and slowest frame the GPU produced, after any cap.
    fastest_fps: float
    slowest_fps: float


class RunResponse(FramesResponse):
    """``POST /api/frames``: a reader's scenario in the trace's own shape."""

    inputs: Scenario
    summary: RunSummary
    # The choices the inputs accept, so the UI does not hard-code them.
    min_hz_choices: list[int]
    max_hz_choices: list[int]
    cap_fps_choices: list[int]


class Explain(CamelModel):
    """One equation the labs test, with the prose that explains it."""

    id: str
    title: str
    equation: str
    explanation: str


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


# --- GET /api/lcresponse (DCI-313, app/lcresponse.py) -------------------------

class LcConstant(CamelModel):
    """One of the cell's constants. All are estimates."""

    name: str
    value: str


class LcTransition(CamelModel):
    """Grey ``start`` to grey ``end`` with no overdrive: 10 to 90 % time."""

    start: int
    end: int
    ms: float


class LcOverdriven(CamelModel):
    """The same transition driven for one frame at the voltage that would
    land it, where one exists inside the drive limits."""

    start: int
    end: int
    volts: float
    lands: bool
    # Of the step still to go when the frame ends.
    residual_percent: float
    ms: float | None


class LcHeld(CamelModel):
    """A voltage chosen for the short frame, held for the long one. Levels in
    percent of white."""

    start: int
    end: int
    target: float
    reached: float
    volts_short: float
    volts_long: float


class LcVrr(CamelModel):
    """Worst miss over the whole refresh range, percent of white, for each
    way of choosing the voltage."""

    start: int
    end: int
    target: float
    short_table_miss: float
    one_table_volts: float
    one_table_miss: float
    two_table_miss: float
    line_miss: float
    three_point_miss: float


class LcCeiling(CamelModel):
    """A rise attempted inside one scan at the twin's ceiling rate."""

    start: int
    end: int
    lands: bool
    volts: float
    residual_percent: float


class LcRefinement(CamelModel):
    """The headline figures under one refinement of the model."""

    key: str
    label: str
    threshold_volts: float
    dark_grey_volts: float
    white_volts: float
    dark_rise_ms: float
    full_rise_ms: float
    full_fall_ms: float
    held_reached: float


class LcResponseModel(CamelModel):
    """``GET /api/lcresponse``: a VA cell's response from its director
    equation. Estimated constants throughout."""

    title: str
    note: str
    limits: str
    short_hz: int
    long_hz: int
    ceiling_hz: int
    threshold_volts: float
    elastic_time_ms: float
    # 1 / first-mode growth rate at the darkest grey's voltage.
    dark_grey_time_constant_ms: float
    levels: list[int]
    level_volts: list[float]
    level_percent_of_white: list[float]
    constants: list[LcConstant]
    plain: list[LcTransition]
    overdriven: list[LcOverdriven]
    held: list[LcHeld]
    vrr: list[LcVrr]
    ceiling: list[LcCeiling]
    refinements: list[LcRefinement]
    # [milliseconds, percent of white]: black to the darkest grey at the
    # short frame's voltage and at the long frame's.
    curve_short: list[list[float]]
    curve_long: list[list[float]]
    sources: list[SourceLink]


# --- GET /api/lcsettle (DCI-313, app/lcsettle.py) ------------------------------

class LcSettleFrame(CamelModel):
    """One frame of a trace taken as one grey step from rest on the director
    model's cell. Levels in percent of white."""

    index: int
    # Scan start to the next scan start: how long the frame's drive acts.
    hold_ms: float
    # The hold the drive was chosen for; None with overdrive off.
    expected_hold_ms: float | None
    volts: float
    # The policy wanted a voltage outside 0 to the drive limit.
    clipped: bool
    # How long the frame stays lit (app/blur.py).
    persistence_ms: float
    # From the scan until the pixel is within 10 % of the step for good.
    pixel_settle_ms: float
    settled_in_hold: bool
    overshoot_of_white: float
    at_next_scan_of_white: float
    blur_px: float = camel("blurPx")
    # Speed x (persistence + settle): the spec's sum, an upper estimate.
    blur_with_settle_px: float = camel("blurWithSettlePx")


class LcSettlePolicyRun(CamelModel):
    policy: Literal["off", "fixed", "variable"]
    label: str
    frames_settled_in_hold: int
    worst_settle_ms: float
    worst_settle_frame: int | None
    worst_overshoot_of_white: float
    worst_overshoot_frame: int | None
    frames: list[LcSettleFrame]


class LcSettleModel(CamelModel):
    """``GET /api/lcsettle``: the trace's own frames with the pixel's settle
    time added to the smear. Estimated cell constants throughout."""

    scenario: str
    transition: Literal["0-63", "63-127", "0-255", "255-0"]
    start: int
    end: int
    start_of_white: float
    target_of_white: float
    speed_px_per_s: int = camel("speedPxPerS")
    transitions: list[str]
    policies: list[LcSettlePolicyRun]
    title: str
    note: str
    limits: str
    sources: list[SourceLink]


# --- the model against a measured matrix (DCI-313, GET /api/lcfit) -----------


class LcFitCell(CamelModel):
    """One transition of the measured 8 x 8 matrix. Levels are 1 to 8."""

    start: int
    end: int
    measured_ms: float
    fitted_ms: float
    published_ms: float
    # fitted / measured - 1, percent
    fitted_error_percent: float


class LcFitParam(CamelModel):
    name: str
    paper: str
    fitted: str


class LcFitModel(CamelModel):
    title: str
    note: str
    limits: str
    levels: int
    transitions: int
    within_percent: int
    fitted_within: int
    published_within: int
    fitted_rms_percent: float
    published_rms_percent: float
    measured_threshold_volts: float
    fitted_threshold_volts: float
    published_threshold_volts: float
    params: list[LcFitParam]
    cells: list[LcFitCell]
    misses: list[LcFitCell]
    sources: list[SourceLink]
