"""Data models for the NVIDIA Reflex twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, clickAgeMs, msWaitingInRenderQueue,
...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counters and every field whose
camelCase could be guessed two ways carry an explicit ``camel(...)`` alias.
Checked by hand against ``frontend/src/types.ts``.

The subject is one mouse click's journey to photons, kept as a millisecond
ledger, beside the same click with Reflex off. The hero counter
``msWaitingInRenderQueue`` exists to be 0; ``cfMsWaitingInRenderQueue`` is
the counterfactual, computed by the same frame-loop model.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "peripheral",  # the mouse: switch, microcontroller, USB report
    "input",       # the operating system's input buffer, where a click waits to be sampled
    "pacer",       # the Reflex SDK's sleep call: holds the CPU back, before the sample
    "simulation",  # game logic: reads input, advances the world
    "submission",  # the render thread: turns the world into draw calls
    "driver",      # the graphics driver: turns draw calls into GPU commands
    "queue",       # the render queue between CPU and GPU: the thing Reflex empties
    "gpu",         # the GPU rendering the frame
    "warp",        # Reflex 2 Frame Warp: announced, not released when this twin was written
    "scanout",     # the GPU's display output sending the frame down the cable
    "display",     # the monitor: processing and pixel response
    "markers",     # the SDK's latency markers: the instrumentation over the PC stages
]

# The click's journey, in order. Phases never regress.
ClickPhase = Literal[
    "idle",        # the game is running GPU-bound; no click yet
    "peripheral",  # the switch closes and the mouse reports it over USB
    "sample",      # the click waits for the game's next input sample
    "simulate",    # the game logic acts on it
    "submit",      # the render thread issues the frame's draw calls
    "driver",      # the driver builds the GPU's command buffers
    "queue",       # the hand-off to the GPU: no wait with Reflex, a queue without
    "render",      # the GPU renders the frame
    "scanout",     # the finished frame is sent to the monitor
    "photons",     # the pixels change; the ledger closes
    "warp",        # epilogue: what Reflex 2 Frame Warp is announced to add
]

Mode = Literal["off", "driver-ultra", "reflex"]
Bottleneck = Literal["gpu-bound", "cpu-bound", "display-bound"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StageRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which box the region belongs to: "peripheral", "pc" or "display". The
    # renderer outlines the PC from this field.
    zone: str = "pc"
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class PipelineAnatomy(CamelModel):
    """The click-to-photon map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StageRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ClickState(CamelModel):
    """One stage of the click's journey; pure data the renderer consumes."""

    step: int
    phase: ClickPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]

    # What this stage adds to the click's age, with Reflex on and (cf) off.
    stage_ms: float = camel("stageMs", ge=0)
    cf_stage_ms: float = camel("cfStageMs", ge=0)
    # When this stage starts and ends, in ms since the click, on one clock.
    # Neighbouring stages may overlap (NVIDIA says they do), so a stage can
    # start before the one before it has ended.
    stage_start_ms: float = camel("stageStartMs", default=0.0, ge=0)
    stage_end_ms: float = camel("stageEndMs", default=0.0, ge=0)
    cf_stage_start_ms: float = camel("cfStageStartMs", default=0.0, ge=0)
    cf_stage_end_ms: float = camel("cfStageEndMs", default=0.0, ge=0)
    # How long this stage runs alongside the stage before it.
    overlap_ms: float = camel("overlapMs", default=0.0, ge=0)
    cf_overlap_ms: float = camel("cfOverlapMs", default=0.0, ge=0)
    # How old the click is once this stage has ended: read off the clock (the
    # latest end so far), not added up.
    click_age_ms: float = camel("clickAgeMs", ge=0)
    cf_click_age_ms: float = camel("cfClickAgeMs", ge=0)
    # The running sum of stage times. It runs ahead of the click's age by the
    # overlap, which is why adding stage times gives the wrong latency.
    stage_sum_ms: float = camel("stageSumMs", default=0.0, ge=0)
    cf_stage_sum_ms: float = camel("cfStageSumMs", default=0.0, ge=0)

    # The hero counter: time the click's frame has spent in the render queue.
    # 0 on every step with Reflex on; the cf field is the same model with
    # Reflex off.
    ms_waiting_in_render_queue: float = camel("msWaitingInRenderQueue", ge=0)
    cf_ms_waiting_in_render_queue: float = camel("cfMsWaitingInRenderQueue", ge=0)
    # Time the finished CPU work has spent blocked because the queue was full
    # (NVIDIA's "CPU back pressure").
    ms_blocked_by_back_pressure: float = camel("msBlockedByBackPressure", ge=0)
    cf_ms_blocked_by_back_pressure: float = camel("cfMsBlockedByBackPressure", ge=0)

    # How long Reflex holds the CPU back each frame, before the input sample.
    pacer_sleep_ms: float = camel("pacerSleepMs", ge=0)
    # Frame rate in each run. Reflex does not raise it.
    frames_per_second: float = camel("framesPerSecond", ge=0)
    cf_frames_per_second: float = camel("cfFramesPerSecond", ge=0)

    # Reflex 2 Frame Warp: not released when this twin was written. The
    # modelled age of a camera movement is None until the epilogue step.
    frame_warp_shipping: bool = camel("frameWarpShipping", default=False)
    aim_age_ms_with_frame_warp: float | None = camel(
        "aimAgeMsWithFrameWarp", default=None
    )

    # UI dwell ticks; the stage that takes longest gets the most.
    cycle_cost: int = 1


class StageSpan(CamelModel):
    """One stage of one setting's click, on the same clock as the trace."""

    stage: str
    start_ms: float = camel("startMs", ge=0)
    end_ms: float = camel("endMs", ge=0)
    # How long this stage runs alongside the stage before it.
    overlap_ms: float = camel("overlapMs", default=0.0, ge=0)


class ModeRow(CamelModel):
    """The same click under one setting and one bottleneck, from the same model."""

    id: str
    label: str
    bottleneck: Bottleneck
    mode: Mode
    # Clock time the CPU side takes per frame, and the sum of its three
    # stage times (larger, because the stages overlap).
    cpu_ms: float = camel("cpuMs")
    cpu_stage_sum_ms: float = camel("cpuStageSumMs", default=0.0)
    gpu_ms: float = camel("gpuMs")
    frame_period_ms: float = camel("framePeriodMs")
    frames_per_second: float = camel("framesPerSecond")
    back_pressure_ms: float = camel("backPressureMs")
    queue_ms: float = camel("queueMs")
    pacer_sleep_ms: float = camel("pacerSleepMs")
    end_to_end_ms: float = camel("endToEndMs")
    # The naive sum of stage times, and how far it overshoots the clock.
    stage_sum_ms: float = camel("stageSumMs", default=0.0)
    overlap_ms: float = camel("overlapMs", default=0.0)
    # Against Reflex off under the same bottleneck.
    saved_ms: float = camel("savedMs")
    basis: str
    # Every stage's start and end under this setting, in stage order; the
    # clock strip draws these.
    spans_ms: list[StageSpan] = camel("spansMs", default_factory=list)


class ClickResponse(CamelModel):
    trace: list[ClickState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    # Click to photons, read off the clock: the last stage's end less the
    # first stage's start.
    end_to_end_ms: float
    cf_end_to_end_ms: float
    saved_ms: float
    # The sum of the stage times, which is not the latency.
    stage_sum_ms: float = 0.0
    cf_stage_sum_ms: float = 0.0
    modes: list[ModeRow]
    intro_title: str = ""
    intro: str = ""


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the GPU-bound click or its failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What is documented and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class ScenarioClickResponse(ClickResponse):
    """``GET /api/click?scenario=<id>``: the same shape, plus which scenario."""

    scenario: ScenarioInfo


class JitterPoint(CamelModel):
    """The frame loop with wobbling times, at one safety margin."""

    margin_ms: float = camel("marginMs", ge=0)
    mean_latency_ms: float = camel("meanLatencyMs")
    p99_latency_ms: float = camel("p99LatencyMs")
    # Share of GPU time spent idle: counted in the simulation, and from the
    # normal loss function.
    gpu_idle_pct: float = camel("gpuIdlePct")
    closed_form_idle_pct: float = camel("closedFormIdlePct")
    # Chance that a given frame finds the GPU idle, from the closed form.
    idle_frame_pct: float = camel("idleFramePct")


class JitterQuantile(CamelModel):
    """The margin at which a chosen share of frames leaves the GPU waiting."""

    idle_frame_pct: float = camel("idleFramePct")
    margin_ms: float = camel("marginMs")


class JitterStudy(CamelModel):
    """``jitter.py``'s results. Every input is an estimate of this twin's."""

    sigma_cpu_ms: float = camel("sigmaCpuMs")
    sigma_gpu_ms: float = camel("sigmaGpuMs")
    sigma_ms: float = camel("sigmaMs")
    cpu_ms: float = camel("cpuMs")
    gpu_ms: float = camel("gpuMs")
    frames: int
    seed: int
    predictor: str
    # w / k: what a millisecond of latency is worth against a millisecond of
    # GPU idle. The best margin is where the idle-frame chance equals it.
    latency_weight: float = camel("latencyWeight")
    best: JitterPoint
    # Sample to end of GPU render with exact frame times: Reflex on, and off.
    exact_latency_ms: float = camel("exactLatencyMs")
    off_latency_ms: float = camel("offLatencyMs")
    points: list[JitterPoint]
    quantiles: list[JitterQuantile]
    summary: str
    model_note: str = camel("modelNote")


class JitterClickResponse(ScenarioClickResponse):
    """``?scenario=jitter``: the exact-times click plus the jitter study."""

    jitter: JitterStudy


class CapRow(CamelModel):
    """One refresh rate on the ceiling scenario's machine: V-SYNC on with no
    pacing against Reflex and its cap."""

    refresh_hz: int = camel("refreshHz")
    cap_fps: int = camel("capFps")
    vsync_fps: float = camel("vsyncFps")
    reflex_fps: float = camel("reflexFps")
    frames_given_up: float = camel("framesGivenUp")
    # Back pressure plus queue wait without pacing; 0 with the cap.
    wait_removed_ms: float = camel("waitRemovedMs", ge=0)
    # Click to photons, unpaced less capped. Negative when the machine never
    # reaches the display's ceiling, so there was no wait to remove.
    saved_ms: float = camel("savedMs")


class CeilingStudy(CamelModel):
    """``?scenario=refresh-ceiling``: the display as the thing that is full."""

    refresh_hz: int = camel("refreshHz")
    refresh_period_ms: float = camel("refreshPeriodMs")
    cap_fps: int = camel("capFps")
    cap_rule: str = camel("capRule")
    rows: list[CapRow]
    summary: str
    model_note: str = camel("modelNote")
    range_note: str = camel("rangeNote")


class CeilingClickResponse(ScenarioClickResponse):
    """``?scenario=refresh-ceiling``: the capped click plus the cap table."""

    ceiling: CeilingStudy


class MonitorRow(CamelModel):
    """One monitor's scanout, and the click with only that stage changed."""

    id: str
    label: str
    #: "constant", "reduced blanking" or "tightest fit".
    basis: str
    note: str
    #: 0 for the trace's constant, which has no timing.
    refresh_hz: int = camel("refreshHz", ge=0)
    v_total: int = camel("vTotal", ge=0)
    line_time_us: float = camel("lineTimeUs", ge=0)
    scanout_ms: float = camel("scanoutMs", ge=0)
    end_to_end_ms: float = camel("endToEndMs", ge=0)
    cf_end_to_end_ms: float = camel("cfEndToEndMs", ge=0)
    #: Against the trace's 2 ms constant, at this response's mouse rate.
    change_ms: float = camel("changeMs")


class LedgerStage(CamelModel):
    """One stage of the recomputed click, Reflex on beside Reflex off."""

    stage: str
    ms: float = Field(ge=0)
    cf_ms: float = camel("cfMs", ge=0)
    start_ms: float = camel("startMs", ge=0)
    end_ms: float = camel("endMs", ge=0)
    cf_start_ms: float = camel("cfStartMs", ge=0)
    cf_end_ms: float = camel("cfEndMs", ge=0)
    #: True where the what-if changed this stage's duration.
    changed: bool = False


class LedgerResponse(CamelModel):
    """The click's ledger with the monitor and the mouse chosen (DCI-339,
    DCI-347). With neither chosen it is the trace's own ledger."""

    monitor: MonitorRow
    monitors: list[MonitorRow]
    mouse_rate_hz: int = camel("mouseRateHz", gt=0)
    default_mouse_rate_hz: int = camel("defaultMouseRateHz", gt=0)
    #: Average wait for the next report at that rate, and with the mouse's
    #: own 1 ms the peripheral stage.
    poll_wait_ms: float = camel("pollWaitMs", ge=0)
    worst_poll_wait_ms: float = camel("worstPollWaitMs", ge=0)
    peripheral_ms: float = camel("peripheralMs", ge=0)
    stages: list[LedgerStage]
    end_to_end_ms: float = camel("endToEndMs", ge=0)
    cf_end_to_end_ms: float = camel("cfEndToEndMs", ge=0)
    saved_ms: float = camel("savedMs")
    stage_sum_ms: float = camel("stageSumMs", ge=0)
    #: Against the trace's click (23.5 ms): negative is sooner.
    change_ms: float = camel("changeMs")
    #: The trace's own figures, for the comparison.
    trace_end_to_end_ms: float = camel("traceEndToEndMs", ge=0)
    trace_cf_end_to_end_ms: float = camel("traceCfEndToEndMs", ge=0)
    #: Slowest monitor's scanout less the fastest's: what the monitor can buy.
    monitor_spread_ms: float = camel("monitorSpreadMs", ge=0)
    #: What going from the default mouse rate to this one takes off the wait.
    mouse_saved_ms: float = camel("mouseSavedMs")
    aim_age_ms_with_frame_warp: float = camel("aimAgeMsWithFrameWarp", ge=0)
    summary: str
    scan_note: str = camel("scanNote")
    mouse_note: str = camel("mouseNote")
    model_note: str = camel("modelNote")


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
