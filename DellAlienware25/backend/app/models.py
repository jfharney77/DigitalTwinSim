"""Data models for the Alienware 25 320Hz Gaming Monitor (AW2525HM) twin.

snake_case in Python, camelCase over the wire (``twinkit.models.CamelModel``).
The hero counters are ``refreshHzDelivered`` and ``midScreenMs``: the refresh
rate the port allows, and how fast that rate draws the picture.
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
    "peripheral",  # the USB hub
    "power",       # the power supply
]

LinkPhase = Literal[
    "standby",
    "hdmi_plug",
    "hdmi_ask_320",
    "hdmi_standard_blank",
    "hdmi_255",
    "dp_plug",
    "dp_320",
    "dp_ten_bit",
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
    """One moment of the computer and the monitor agreeing on a mode."""

    step: int
    phase: LinkPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    #: "none", "hdmi" or "displayport".
    input: str
    #: The port's ceiling on the pixel clock at the depth in play, MHz; 0 with
    #: no cable.
    port_ceiling_mhz: float = camel("portCeilingMhz", ge=0)

    #: What the computer asks for. 0 when nothing is asked.
    requested_refresh_hz: int = camel("requestedRefreshHz", ge=0)
    requested_bits: int = camel("requestedBits", ge=0)
    requested_clock_mhz: float = camel("requestedClockMhz", ge=0)
    #: The asked pixel clock as a percentage of the port's ceiling; over 100
    #: is refused.
    requested_use_pct: float = camel("requestedUsePct", ge=0)

    #: What is on the cable. All 0 while there is no picture.
    refresh_hz_delivered: int = camel("refreshHzDelivered", ge=0)
    bits_per_colour: int = camel("bitsPerColour", ge=0)
    pixel_clock_mhz: float = camel("pixelClockMhz", ge=0)
    link_use_pct: float = camel("linkUsePct", ge=0, le=100)
    #: DisplayPort only: the stream and the link's payload, Gb/s.
    stream_gbps: float = camel("streamGbps", ge=0)
    link_gbps: float = camel("linkGbps", ge=0)
    v_total: int = camel("vTotal", ge=0)
    v_blank_lines: int = camel("vBlankLines", ge=0)
    v_blank_ms: float = camel("vBlankMs", ge=0)
    line_time_us: float = camel("lineTimeUs", ge=0)
    #: Time to draw the top half of the screen, and all of it, ms.
    mid_screen_ms: float = camel("midScreenMs", ge=0)
    active_scan_ms: float = camel("activeScanMs", ge=0)
    #: "", "reduced blanking" or "tightest fit": how the timing was estimated.
    timing_basis: str = camel("timingBasis", default="")

    wall_watts: float = camel("wallWatts", ge=0)
    elapsed_ms: int = camel("elapsedMs", ge=0)
    cycle_cost: int = camel("cycleCost", default=1)


class ModeRow(CamelModel):
    """One row of the table of modes. Every figure is the twin's estimate."""

    id: str
    label: str
    port: str
    refresh_hz: int = camel("refreshHz")
    bits_per_colour: int = camel("bitsPerColour")
    v_total: int = camel("vTotal")
    v_blank_lines: int = camel("vBlankLines")
    pixel_clock_mhz: float = camel("pixelClockMhz")
    link_use_pct: float = camel("linkUsePct")
    fits: bool
    line_time_us: float = camel("lineTimeUs")
    mid_screen_ms: float = camel("midScreenMs")
    basis: str


class Limits(CamelModel):
    """Where each port runs out for this panel, on the reduced-blanking rule."""

    hdmi_ceiling_mhz: float = camel("hdmiCeilingMhz")
    dp_payload_gbps: float = camel("dpPayloadGbps")
    hdmi_max_hz_reduced_blanking: int = camel("hdmiMaxHzReducedBlanking")
    dp_max_hz_8bit: int = camel("dpMaxHz8bit")
    dp_max_hz_10bit: int = camel("dpMaxHz10bit")
    hdmi_255_max_blank_lines: int = camel("hdmi255MaxBlankLines")
    hdmi_255_max_blank_ms: float = camel("hdmi255MaxBlankMs")
    #: What each faster mode takes off the time to mid-screen at 240 Hz, ms.
    hdmi_255_saves_ms: float = camel("hdmi255SavesMs")
    dp_320_saves_ms: float = camel("dp320SavesMs")


class LinkResponse(CamelModel):
    trace: list[LinkState]
    viz: Viz | None = None
    modes: list[ModeRow]
    limits: Limits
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
