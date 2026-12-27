"""Data models for the Alienware 27 4K QD-OLED (AW2725Q) twin.

snake_case in Python, camelCase over the wire (``twinkit.models.CamelModel``).
The hero counter is ``wrongCalls``: on how many steps so far the panel the
crossover rule names is not the panel whose finest detail is smaller. It
exists to read 0. Beside it sit ``speedMmS``, both panels' ``DetailMm`` and
the pixels a second each asks of the graphics card.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # the computer's graphics card
    "videolink",   # a picture cable
    "videoin",     # a socket on the monitor that takes a picture
    "controller",  # the receiver that unpacks the link and drives the panel
    "panel",       # one layer of the QD-OLED stack
    "heatsink",    # the graphite film behind the panel
    "vent",        # the air gap between the panel and the back housing
    "power",       # the power supply
    "pixels",      # a strip of pixels drawn to scale, one per monitor
]

PanPhase = Literal["still", "slow", "crossover", "fast", "whip"]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class Region(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    zone: str = "monitor"
    photo: Photo | None = None
    #: Only on the two pixel strips: the monitor's pixel pitch and refresh
    #: rate (Dell), which the drawing rules the strip off in.
    pitch_mm: float | None = camel("pitchMm", default=None)
    hz: int | None = None


class Wire(CamelModel):
    a: str
    b: str
    path: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class Anatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[Region]
    wires: list[Wire] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PanState(CamelModel):
    """One speed of one pan, on both monitors at once."""

    step: int
    phase: PanPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    #: How fast the object crosses the glass, mm a second, and the same in
    #: widths of the 4K panel (587.52 mm) a second.
    speed_mm_s: float = camel("speedMmS", ge=0)
    screen_widths_per_s: float = camel("screenWidthsPerS", ge=0)

    #: Movement while one frame is held, mm: speed / refresh rate.
    q_motion_mm: float = camel("qMotionMm", ge=0)
    d_motion_mm: float = camel("dMotionMm", ge=0)
    #: The finest detail, mm: the larger of one pixel and that movement.
    q_detail_mm: float = camel("qDetailMm", gt=0)
    d_detail_mm: float = camel("dDetailMm", gt=0)
    #: What sets it: "pixel", "motion", or "both" at the threshold itself.
    q_limit: str = camel("qLimit")
    d_limit: str = camel("dLimit")
    #: The 4K panel's finest detail over the QHD panel's. Under 1: 4K is finer.
    detail_ratio: float = camel("detailRatio", gt=0)

    #: "aw2725q", "aw2725d" or "tie": whose finest detail is smaller.
    winner: str
    #: The same call from the crossover speed alone.
    rule_winner: str = camel("ruleWinner")
    detail_winner_matches_rule: bool = camel("detailWinnerMatchesRule")
    #: Steps so far on which the two calls disagree. The hero counter; 0.
    wrong_calls: int = camel("wrongCalls", ge=0)

    #: Movement during the 0.03 ms grey-to-grey time, mm. Shown, not added in.
    gtg_smear_mm: float = camel("gtgSmearMm", ge=0)

    #: Pixels the graphics card fills each second at full refresh. These do
    #: not change with the pan; they are the bill for either choice.
    q_pixels_per_s: int = camel("qPixelsPerS", gt=0)
    d_pixels_per_s: int = camel("dPixelsPerS", gt=0)

    elapsed_ms: int = camel("elapsedMs", ge=0)
    cycle_cost: int = camel("cycleCost", default=1)


class PanelRow(CamelModel):
    """One monitor: Dell's figures and what follows from them."""

    id: str
    model: str
    name: str
    width_px: int = camel("widthPx")
    height_px: int = camel("heightPx")
    hz: int
    pitch_mm: float = camel("pitchMm")
    ppi: int
    #: Derived: pixels across x pitch.
    width_mm: float = camel("widthMm")
    #: Derived: the distance at which one pixel is one arcminute, mm.
    arcminute_mm: float = camel("arcminuteMm")
    #: Derived: pitch x refresh rate, mm a second.
    threshold_mm_s: float = camel("thresholdMmS")
    #: Derived: movement per frame at one of its own screen widths a second.
    motion_at_one_width_mm: float = camel("motionAtOneWidthMm")
    pixels_per_s: int = camel("pixelsPerS")
    operating_w: float = camel("operatingW")
    max_w: float = camel("maxW")
    price_usd: float = camel("priceUsd")
    url: str


class LinkRow(CamelModel):
    """One mode's pixel clock against one port at one colour depth."""

    id: str
    panel: str
    #: "guide" (Dell's timing table), "rb2" or "rb1" (estimates).
    clock_basis: str = camel("clockBasis")
    clock_label: str = camel("clockLabel")
    clock_is_estimate: bool = camel("clockIsEstimate")
    clock_mhz: float = camel("clockMhz")
    port: str
    port_label: str = camel("portLabel")
    bits_per_colour: int = camel("bitsPerColour")
    gbps: float
    capacity_gbps: float = camel("capacityGbps")
    share: float
    fits: bool
    #: The most bits a pixel could have and still fit this port uncompressed.
    max_bits_per_pixel: float = camel("maxBitsPerPixel")
    gbps_at_dsc_max: float = camel("gbpsAtDscMax")
    fits_with_dsc: bool = camel("fitsWithDsc")
    #: What Dell's own text says about this port on this monitor.
    dell_says: str = camel("dellSays")


class PanResponse(CamelModel):
    trace: list[PanState]
    viz: Viz | None = None
    panels: list[PanelRow]
    links: list[LinkRow]
    #: Where the two detail curves cross, mm a second.
    crossover_mm_s: float = camel("crossoverMmS")
    #: Above both thresholds, the 4K panel's smear over the QHD panel's.
    fast_blur_ratio: float = camel("fastBlurRatio")
    #: The 4K panel's pixels a second over the QHD panel's.
    pixel_ratio: float = camel("pixelRatio")
    #: Still, the QHD pixel over the 4K pixel.
    still_ratio: float = camel("stillRatio")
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
