"""Data models for the Dell 27 Plus 4K Monitor (S2725QS) twin.

snake_case in Python, camelCase over the wire (``twinkit.models.CamelModel``).
The hero counters are ``refreshHzDelivered`` and ``colourDepthBitsDelivered``:
what actually arrives at the panel, against what was asked for.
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
    "peripheral",  # the speakers
    "power",       # the power supply
]

LinkPhase = Literal[
    "unplugged",
    "hotplug",
    "edid",
    "train",
    "request",
    "refuse",
    "eight_bit",
    "sixty_hz",
    "hdmi_plug",
    "hdmi_rate",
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


class LinkState(CamelModel):
    """One moment of the laptop and the monitor agreeing on a picture."""

    step: int
    phase: LinkPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    #: "none", "displayport" or "hdmi".
    input: str
    requested_refresh_hz: int = camel("requestedRefreshHz", ge=0)
    requested_bits: int = camel("requestedBits", ge=0)
    #: "rgb" or "422".
    chroma: str
    #: The stream asked for or being sent, Gb/s (0 when nothing is asked).
    gbps_needed: float = camel("gbpsNeeded", ge=0)
    #: The trained link's payload, Gb/s; 0 when there is none or it is not published.
    link_gbps: float = camel("linkGbps", ge=0)
    share_of_link: float = camel("shareOfLink", ge=0)

    #: What reaches the panel. 0 for no picture; for bits, also 0 where the
    #: depth is not established (see ``depth_established``).
    refresh_hz_delivered: int = camel("refreshHzDelivered", ge=0)
    colour_depth_bits_delivered: int = camel("colourDepthBitsDelivered", ge=0)
    depth_established: bool = camel("depthEstablished", default=True)
    gbps_delivered: float = camel("gbpsDelivered", ge=0)

    wall_watts: float = camel("wallWatts", ge=0)
    elapsed_ms: int = camel("elapsedMs", ge=0)
    cycle_cost: int = camel("cycleCost", default=1)


class ModeRow(CamelModel):
    """One row of the fit table."""

    id: str
    label: str
    active_gbps: float = camel("activeGbps")
    gbps: float
    share_of_dp14: float = camel("shareOfDp14")
    fits: bool
    timing: str


class FrlRow(CamelModel):
    label: str
    payload_gbps: float = camel("payloadGbps")
    fits_8: bool = camel("fits8")
    fits_10: bool = camel("fits10")


class LinkResponse(CamelModel):
    trace: list[LinkState]
    viz: Viz | None = None
    dp14_gbps: float = camel("dp14Gbps")
    modes: list[ModeRow]
    #: What the fit at 120 Hz would be under other pixel clocks.
    timings: list[ModeRow]
    frl_rates: list[FrlRow] = camel("frlRates")
    #: The highest 120 Hz pixel clock at which 8 bits still fits DP 1.4, MHz.
    max_clock_8bit_mhz: float = camel("maxClock8bitMhz")
    intro_title: str = ""
    intro: str = ""


class ChromaStrip(CamelModel):
    """A small test strip as sent and as rebuilt from 4:2:2 (TI-005)."""

    id: str
    label: str
    width: int
    height: int
    #: Row-major "#rrggbb" pixels.
    source: list[str]
    received: list[str]
    #: Largest channel difference of each pixel, codes out of 255.
    error: list[int]
    max_error: int = camel("maxError")
    changed_pixels: int = camel("changedPixels")
    max_luma_shift_unclipped: float = camel("maxLumaShiftUnclipped")
    max_luma_shift_clipped: float = camel("maxLumaShiftClipped")
    #: Text for a screen reader.
    description: str
    takeaway: str


class ChromaResponse(CamelModel):
    strips: list[ChromaStrip]
    luma_width: int = camel("lumaWidth")
    luma_height: int = camel("lumaHeight")
    chroma_width: int = camel("chromaWidth")
    chroma_height: int = camel("chromaHeight")
    luma_ppi: int = camel("lumaPpi")
    chroma_ppi_horizontal: int = camel("chromaPpiHorizontal")
    summary: str
    offered: str
    method: str
    display_note: str = camel("displayNote")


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
