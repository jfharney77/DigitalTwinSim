"""Data models for the NVIDIA DLSS twin (DLSS 4.5: Super Resolution, Ray
Reconstruction, Multi Frame Generation).

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, renderedPixelShare, pixelsUnaccounted,
holdBackMs, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): every state field carries an explicit
``camel(...)`` alias, so a change to the alias generator cannot silently rename
one. Checked by hand against ``frontend/src/types.ts``.

The subject is one second of picture on a 4K, 240 Hz display, kept as a pixel
ledger: every displayed pixel is either rendered by the game, inferred by the
upscaler inside a rendered frame, or part of a frame the game never drew. The
hero counter ``renderedPixelShare`` is the rendered part of that ledger over
the whole, and ``pixelsUnaccounted`` exists to be 0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.flow import FlowPath
from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "engine",     # the game: simulation, and the only place input is read
    "input",      # mouse and keyboard
    "render",     # the renderer: rasterisation or path tracing at render resolution
    "buffer",     # what the renderer hands on: colour, depth, motion vectors
    "model",      # a neural network run on the GPU's tensor cores
    "history",    # previous output frames, fed back to the upscaler
    "pacing",     # the display engine that spaces frames out (flip metering)
    "compute",    # tensor cores: the GPU time the models take
    "memory",     # video memory the models occupy
    "display",    # the 4K 240 Hz panel
    "rendered",   # displayed pixels that the renderer shaded
    "upscaled",   # displayed pixels inferred inside a rendered frame
    "generated",  # a whole displayed frame the game never drew
    "slots",      # the panel's refresh slots across one rendered-frame interval
    "sample",     # the moment input is read, drawn under the frame it reaches
]

# One second of output, assembled stage by stage. Phases never regress.
PixelPhase = Literal[
    "native",    # the counterfactual: every displayed pixel rendered
    "render",    # a quarter of the pixels, plus depth and motion vectors
    "upscale",   # Super Resolution fills each rendered frame out to 4K
    "generate",  # Multi Frame Generation: three more frames per rendered one
    "pace",      # flip metering spaces the frames evenly
    "display",   # the panel shows them; the ledger closes on what is shown
    "latency",   # the cost: input is read at the rendered rate
    "cost",      # the cost: GPU time and video memory for the models
    "shift",     # Dynamic Multi Frame Generation moves to 6X in a heavier scene
    # The input-starved failure scenario only (``app/scenarios.py``):
    "steady",    # Dynamic mode on the happy path's scene: 5X fills the panel from 48
    "heavier",   # the scene gets heavier; 6X holds the panel at 240
    "ceiling",   # heavier again; 6X is the highest multiplier and the panel is 12 short
    "starved",   # heavier again; the panel is 66 frames short
    # The fixed-share what-if only: the part of a frame that does not shrink.
    "share-0",
    "share-20",
    "share-40",
    "share-60",
]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class PipelineRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "pc", "gpu", "display"
    # or "ledger". The renderer outlines the GPU and the ledger from it.
    zone: str = "gpu"
    photo: Photo | None = None


class Wire(CamelModel):
    """A connection between two regions, as data. ``path`` is what it carries:
    "frames", "data" (depth and motion vectors), "input" or "control"."""

    a: str
    b: str
    path: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class PipelineAnatomy(CamelModel):
    """The pipeline map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[PipelineRegion]
    wires: list[Wire] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    # Optional: where frames and pixels travel on the map, for the moving
    # markers (twinkit.flow). Each path names the trace field with its rate.
    flow_paths: list[FlowPath] = Field(default_factory=list)


class PixelState(CamelModel):
    """One stage of one second of output; pure data the renderer consumes."""

    step: int
    phase: PixelPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str] = camel("activeRegions")

    # The setting in force.
    render_width_px: int = camel("renderWidthPx", ge=1)
    render_height_px: int = camel("renderHeightPx", ge=1)
    output_width_px: int = camel("outputWidthPx", ge=1)
    output_height_px: int = camel("outputHeightPx", ge=1)
    # Displayed frames per rendered frame once generation is on: 1, 4 or 6.
    frame_multiplier: int = camel("frameMultiplier", ge=1, le=6)
    upscaling: bool
    generating: bool
    paced: bool
    on_panel: bool = camel("onPanel")

    # Frames in this second.
    rendered_frames: int = camel("renderedFrames", ge=0)
    generated_frames: int = camel("generatedFrames", ge=0)
    frames_out: int = camel("framesOut", ge=0)
    # The panel's refresh slots in one second, and how many slots each frame
    # is held for when the frames are spread evenly.
    display_slots: int = camel("displaySlots", ge=1)
    slots_per_frame: float = camel("slotsPerFrame", ge=0)

    # The pixel ledger for the second, in pixels:
    #   displayed_pixels == rendered_pixels + upscaled_pixels + generated_pixels
    rendered_pixels: int = camel("renderedPixels", ge=0)
    upscaled_pixels: int = camel("upscaledPixels", ge=0)
    generated_pixels: int = camel("generatedPixels", ge=0)
    displayed_pixels: int = camel("displayedPixels", ge=0)
    # displayed - rendered - upscaled - generated. Exists to be 0.
    pixels_unaccounted: int = camel("pixelsUnaccounted", ge=0, le=0)
    # What the panel shows in a second, and how far the pipeline is from it.
    panel_pixels_per_second: int = camel("panelPixelsPerSecond", ge=0)
    pixels_short_of_panel: int = camel("pixelsShortOfPanel", ge=0)

    # The hero counter: rendered / displayed, as an exact fraction in lowest
    # terms and as a number.
    rendered_share_num: int = camel("renderedShareNum", ge=1)
    rendered_share_den: int = camel("renderedShareDen", ge=1)
    rendered_pixel_share: float = camel("renderedPixelShare", gt=0, le=1)

    # Latency. Input is read once per rendered frame; a generated frame reads
    # none. Interpolation shows the newest rendered frame only after the
    # frames generated before it, so it is held back by (multiplier - 1)
    # display intervals.
    input_sample_hz: float = camel("inputSampleHz", ge=0)
    displayed_hz: float = camel("displayedHz", ge=0)
    input_interval_ms: float = camel("inputIntervalMs", ge=0)
    display_interval_ms: float = camel("displayIntervalMs", ge=0)
    hold_back_intervals: int = camel("holdBackIntervals", ge=0)
    hold_back_ms: float = camel("holdBackMs", ge=0)
    # What the input interval would be if every displayed frame were rendered.
    cf_input_interval_ms: float = camel("cfInputIntervalMs", ge=0)

    # GPU time for the second, in microseconds. The render time is
    # illustrative; the two model times are NVIDIA's RTX 5090 figures at 4K:
    #   render_us + upscale_us + generate_us + unspent_us == 1,000,000
    render_us: int = camel("renderUs", ge=0)
    upscale_us: int = camel("upscaleUs", ge=0)
    generate_us: int = camel("generateUs", ge=0)
    unspent_us: int = camel("unspentUs", ge=0)
    # Video memory held by the models that are running (NVIDIA's 4K figures).
    model_vram_mb: int = camel("modelVramMb", ge=0)

    # The counterfactual, computed from the same renderer: the frame rate if
    # all of the GPU's second went on rendering every output pixel.
    cf_native_fps: float = camel("cfNativeFps", ge=0)
    # displayed frames per second over that native rate.
    frame_rate_multiple: float = camel("frameRateMultiple", ge=0)
    # displayed pixels over rendered pixels.
    pixel_multiple: float = camel("pixelMultiple", ge=1)

    # Illustrative narration clock, milliseconds.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the honest cost gets the most.
    cycle_cost: int = camel("cycleCost", default=1)


class ModeRow(CamelModel):
    """One combination of upscaling mode and frame multiplier, and the share
    of displayed pixels it renders. Every row's ledger sums to the panel."""

    id: str
    label: str
    render_width_px: int = camel("renderWidthPx")
    render_height_px: int = camel("renderHeightPx")
    frame_multiplier: int = camel("frameMultiplier")
    rendered_frames: int = camel("renderedFrames")
    rendered_pixels: int = camel("renderedPixels")
    upscaled_pixels: int = camel("upscaledPixels")
    generated_pixels: int = camel("generatedPixels")
    displayed_pixels: int = camel("displayedPixels")
    share_num: int = camel("shareNum")
    share_den: int = camel("shareDen")
    input_sample_hz: float = camel("inputSampleHz")
    hold_back_ms: float = camel("holdBackMs")
    basis: str


class LadderRow(CamelModel):
    """One frame-generation setting on one scene, Performance mode, with the
    output held to the panel's refresh rate (an assumption, see
    ``engine.multiplier_ladder``)."""

    multiplier: int = camel("multiplier", ge=1, le=6)
    # Frames the game renders, and so input reads, a second.
    rendered_fps: int = camel("renderedFps", ge=0)
    # What the card could render at this setting with nothing holding it back.
    card_fps: int = camel("cardFps", ge=0)
    # True where the panel, not the GPU, sets the rendered rate.
    panel_limited: bool = camel("panelLimited")
    frames_shown: int = camel("framesShown", ge=0)
    # The hold-back of interpolation. Not click-to-photon latency.
    added_wait_ms: float = camel("addedWaitMs", ge=0)
    # Against the row above (0 for the first row).
    frames_added: int = camel("framesAdded")
    reads_lost: int = camel("readsLost")
    # True where the frame generation time is the twin's extension of
    # NVIDIA's 2X and 4X figures.
    cost_estimated: bool = camel("costEstimated")


class SceneLadder(CamelModel):
    """The ladder for one of the twin's illustrative scenes."""

    scene: str
    # Render time of one 1080p frame (illustrative).
    render_ms: float = camel("renderMs")
    # Native 4K frame rate: matches ``cfNativeFps`` of a step in this scene.
    native_fps: float = camel("nativeFps")
    rows: list[LadderRow]
    note: str


class LadderTable(CamelModel):
    title: str
    # One sentence shown beside the latency step.
    pointer: str
    basis: str
    scenes: list[SceneLadder]


class ScenarioInfo(CamelModel):
    """One trace this twin can play: the happy path or a failure."""

    id: str
    name: str
    summary: str
    # The one number the scenario is about, in the UI's words.
    hero_metric: str
    # What must still hold while the failure plays.
    holds: str
    # What is sourced and what is this twin's reading.
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


class SpeedupRow(ModeRow):
    """A mode row in the fixed-share what-if: the same row, plus how much
    faster one frame is than native 4K. Only ``/api/fixedshare`` serves it, so
    the default mode table is byte-identical."""

    speedup_vs_native: float = camel("speedupVsNative")


class FixedShareColumn(CamelModel):
    fixed_share: float = camel("fixedShare")
    native_ms: float = camel("nativeMs")
    native_fps: float = camel("nativeFps")
    rows: list[SpeedupRow]


class FixedShareResponse(CamelModel):
    """``GET /api/fixedshare``: the mode comparison at each fixed share."""

    title: str
    note: str
    basis: str
    columns: list[FixedShareColumn]


class PacingMetrics(CamelModel):
    """One pacing run (DCI-353). Latency is the mean time from a frame's
    content instant to its display; judder is the RMS of that time about its
    mean. Estimates, like everything ``/api/pacing`` serves."""

    latency_ms: float
    judder_ms: float
    p99_ms: float = camel("p99Ms")
    judder_px: float
    dropped_share: float
    shown_per_s: float


class PacingRow(CamelModel):
    id: str
    label: str
    pacer: str
    multiplier: int
    mean_ms: float
    cv: float
    # The least time the panel needs for a batch over the mean interval.
    utilisation: float
    vrr: PacingMetrics
    fixed: PacingMetrics
    basis: str


class PacingPoint(CamelModel):
    cv: float
    latency_ms: float
    judder_ms: float
    dropped_share: float


class PacingCurve(CamelModel):
    id: str
    label: str
    points: list[PacingPoint]


class PacingCheck(CamelModel):
    """A closed form beside the simulated figure it should predict."""

    id: str
    label: str
    formula: str
    closed: float
    simulated: float
    unit: str
    # (closed - simulated) / simulated.
    difference: float
    note: str


class PacingRunLength(CamelModel):
    frames: int
    every_ms: float
    short_ms: float


class PacingInputs(CamelModel):
    multiplier: int
    render_ms: float
    upscale_ms: float
    generate_ms: float
    mean_ms: float
    rendered_per_s: float
    shown_per_s: float
    panel_hz: int
    slot_ms: float
    utilisation: float
    # The rendered frame's wait with no wobble: M - 1 output intervals.
    hold_back_intervals: int
    hold_back_ms: float
    cv: float
    alpha: float
    plan_short: float
    cap_fps: int
    seed: int
    frames: int
    warmup: int
    pan_px_per_s: int


class PacingSource(CamelModel):
    label: str
    url: str


class PacingResponse(CamelModel):
    """``GET /api/pacing`` (DCI-353): the pace step with a render-time
    wobble. Not part of any trace."""

    title: str
    intro: str
    lessons: list[str]
    run_length_note: str
    assumptions: str
    inputs: PacingInputs
    rows: list[PacingRow]
    curves: list[PacingCurve]
    checks: list[PacingCheck]
    run_lengths: list[PacingRunLength]
    # The plan-5%-short row with correlated render times; ``cv`` carries the
    # correlation.
    correlated: list[PacingPoint]
    sources: list[PacingSource]


class PixelsResponse(CamelModel):
    trace: list[PixelState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared HeroCounter, LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    output_width_px: int
    output_height_px: int
    output_frame_pixels: int
    panel_hz: int
    panel_pixels_per_second: int
    modes: list[ModeRow]
    # Every frame-generation setting side by side (``engine.ladder_table``).
    multipliers: LadderTable | None = None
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
