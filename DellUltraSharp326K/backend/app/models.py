"""Data models for the Dell UltraSharp 32 6K Monitor (U3224KB) twin.

snake_case in Python, camelCase over the wire (``twinkit.models.CamelModel``).
The hero counters are ``pixelsPerDegree`` and ``resolvablePixels``: how many
of this panel's pixels fit in one degree from where the viewer sits, and
whether a 20/20 eye can still tell two of them apart.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "source",      # the computer
    "videolink",   # a video cable
    "videoin",     # an input socket on the monitor
    "controller",  # the parts that describe the monitor and take its settings
    "scaler",      # the link receiver and scaler
    "panel",       # the LCD panel
    "backlight",   # the light behind it
    "camera",      # the webcam module
    "peripheral",  # the USB hub and network port
    "power",       # the power supply
    "user",        # the person in the chair
]

ChairPhase = Literal[
    "standby",
    "link_thunderbolt",
    "link_mini_dp",
    "lean_in",
    "pixels_vanish",
    "arms_length",
    "desk",
    "lean_back",
    "far",
    "scaling",
]


class Photo(CamelModel):
    url: str
    caption: str
    credit: str


class LinkRegion(CamelModel):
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


class LinkAnatomy(CamelModel):
    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[LinkRegion]
    wires: list[Wire] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class ChairState(CamelModel):
    """One moment: a cable in the monitor and a viewer at some distance."""

    step: int
    phase: ChairPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    #: "none", "thunderbolt" or "mini-dp".
    input: str
    #: What the link carries for the picture, Gb/s; 0 with no cable.
    link_gbps: float = camel("linkGbps", ge=0)
    #: What the picture needs uncompressed, Gb/s; 0 with no picture.
    stream_gbps: float = camel("streamGbps", ge=0)
    #: The uncompressed picture as a percentage of the link; over 100 means
    #: the picture is compressed to fit.
    stream_pct_of_link: float = camel("streamPctOfLink", ge=0)
    #: "n/a" (no picture), "yes" or "no".
    compressed_on_this_input: str = camel("compressedOnThisInput")
    refresh_hz: int = camel("refreshHz", ge=0)
    bits_per_colour: int = camel("bitsPerColour", ge=0)

    #: Eye to panel, square-on, mm.
    viewer_distance_mm: int = camel("viewerDistanceMm", gt=0)
    #: This monitor's pixel as an angle at the eye, arc minutes.
    arcmin_per_pixel: float = camel("arcminPerPixel", gt=0)
    #: Pixels in one degree at this distance: this panel, the 32-inch 4K
    #: panel and the 52-inch panel.
    pixels_per_degree: float = camel("pixelsPerDegree", gt=0)
    ppd_four_k: float = camel("ppdFourK", gt=0)
    ppd_fifty_two: float = camel("ppdFiftyTwo", gt=0)
    #: True while one pixel is wider than one arc minute. Geometry only: it
    #: says nothing about whether the panel is lit.
    resolvable_pixels: bool = camel("resolvablePixels")
    resolvable_four_k: bool = camel("resolvableFourK")
    resolvable_fifty_two: bool = camel("resolvableFiftyTwo")

    wall_watts: float = camel("wallWatts", ge=0)
    elapsed_ms: int = camel("elapsedMs", ge=0)
    cycle_cost: int = camel("cycleCost", default=1)


class PanelRow(CamelModel):
    """One panel of the comparison. The pitch is Dell's; the rest follows."""

    id: str
    label: str
    model: str
    pitch_mm: float = camel("pitchMm")
    ppi: int
    megapixels: float
    #: Where its pixel subtends one arc minute, mm and inches.
    vanish_mm: float = camel("vanishMm")
    vanish_in: float = camel("vanishIn")
    ppd_near: float = camel("ppdNear")
    ppd_desk: float = camel("ppdDesk")
    ppd_back: float = camel("ppdBack")
    on_watts: float = camel("onWatts")
    watts_per_megapixel: float = camel("wattsPerMegapixel")
    source: str


class LinkRow(CamelModel):
    """One way of connecting the monitor: the arithmetic beside Dell's table."""

    id: str
    label: str
    input: str
    link_label: str = camel("linkLabel")
    link_gbps: float = camel("linkGbps")
    refresh_hz: int = camel("refreshHz")
    bits_per_colour: int = camel("bitsPerColour")
    stream_gbps: float = camel("streamGbps")
    use_pct: float = camel("usePct")
    fits_uncompressed: bool = camel("fitsUncompressed")
    #: Dell's user's guide for this connection, in its words; "" when the
    #: guide has no such row.
    guide_says: str = camel("guideSays")
    #: Whether the guide needs compression for this row; None when it has no row.
    guide_needs_dsc: bool | None = camel("guideNeedsDsc", default=None)


class Scaling(CamelModel):
    """What 2x scaling makes of the panel, beside a 4K panel's choices."""

    logical_width: int = camel("logicalWidth")
    logical_height: int = camel("logicalHeight")
    physical_per_logical: int = camel("physicalPerLogical")
    four_k_integer_width: int = camel("fourKIntegerWidth")
    four_k_integer_height: int = camel("fourKIntegerHeight")
    four_k_fractional_width: int = camel("fourKFractionalWidth")
    four_k_fractional_height: int = camel("fourKFractionalHeight")
    #: This panel's 2x workspace over the 4K panel's 1.5x workspace, by area.
    workspace_ratio: float = camel("workspaceRatio")
    #: Logical pixels per degree at the desk distance.
    logical_ppd_desk: float = camel("logicalPpdDesk")


class Distances(CamelModel):
    near_mm: int = camel("nearMm")
    desk_mm: int = camel("deskMm")
    back_mm: int = camel("backMm")
    reference_ppd: float = camel("referencePpd")


class ChairResponse(CamelModel):
    trace: list[ChairState]
    viz: Viz | None = None
    panels: list[PanelRow]
    links: list[LinkRow]
    scaling: Scaling
    distances: Distances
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
