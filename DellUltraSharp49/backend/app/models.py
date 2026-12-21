"""Data models for the Dell UltraSharp 49 Curved USB-C Hub Monitor (U4924DW)
twin.

snake_case in Python, camelCase over the wire (``twinkit.models.CamelModel``).
The hero counter is ``cableTradeOffs``: how many of 60 Hz, 10-bit colour and a
USB 3 hub the desk goes without on the cabling in use. Beside it sit
``refreshHz``, ``colourBits``, ``ethernetUsableGbps`` and ``dpLaneShare``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "source",      # the computer and its USB-C port
    "link",        # one pair of wires inside the USB-C cable
    "videolink",   # a DisplayPort cable
    "usblink",     # a data-only USB-C cable
    "videoin",     # a socket on the monitor that takes a picture
    "usbup",       # the socket that takes data only
    "controller",  # the part that assigns the cable's pairs
    "scaler",      # the link receiver and scaler
    "panel",       # the LCD panel
    "backlight",   # the light behind it
    "hub",         # the USB hub
    "nic",         # the 2.5 Gb/s network port
    "peripheral",  # something plugged into the hub
    "power",       # the power supply
]

LinkPhase = Literal[
    "standby",
    "plug",
    "high_data",
    "ten_bit_ask",
    "high_resolution",
    "older_laptop",
    "older_high_resolution",
    "second_cable",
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
    """One moment of a laptop, its cable or cables, and the monitor."""

    step: int
    phase: LinkPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    #: "none", "dp14" (a laptop whose port trains HBR3) or "dp12" (HBR2).
    host: str
    #: "none", "usbc" (one cable) or "dp+data" (a DisplayPort cable and the
    #: data-only USB-C cable).
    cabling: str
    cables: int = camel("cables", ge=0)
    #: "none", "high_data_speed" or "high_resolution". "none" also when the
    #: picture is not on the USB-C cable, where the setting has nothing to split.
    prioritization: str
    #: What each of the USB-C cable's four fast pairs carries: "dp", "usb3" or "idle".
    pairs: list[str]
    dp_lanes: int = camel("dpLanes", ge=0)
    #: "", "HBR2" or "HBR3".
    lane_rate: str = camel("laneRate")
    #: Picture data the lanes carry, Gb/s; 0 with no link.
    dp_gbps: float = camel("dpGbps", ge=0)

    requested_refresh_hz: int = camel("requestedRefreshHz", ge=0)
    requested_bits: int = camel("requestedBits", ge=0)
    #: The stream asked for, Gb/s, and its share of the lanes (over 1: refused).
    gbps_needed: float = camel("gbpsNeeded", ge=0)
    share_needed: float = camel("shareNeeded", ge=0)

    #: What reaches the panel. ``colour_bits`` is the depth Dell's guide lists
    #: for this cabling (10 means 8 bits plus 2 bits of dithering).
    refresh_hz: int = camel("refreshHz", ge=0)
    colour_bits: int = camel("colourBits", ge=0)
    gbps_delivered: float = camel("gbpsDelivered", ge=0)
    #: Share of the lanes the delivered stream takes.
    dp_lane_share: float = camel("dpLaneShare", ge=0)
    #: Whether pixel clock x bits says 10 bits per colour would fit the lanes
    #: in use at the delivered refresh rate. Arithmetic, not Dell's table.
    ten_bits_would_fit: bool = camel("tenBitsWouldFit", default=False)

    #: "none", "usb2" or "usb3".
    usb_mode: str = camel("usbMode")
    #: What the hub has to share, Gb/s. The USB 2.0 figure is an estimate.
    hub_usable_gbps: float = camel("hubUsableGbps", ge=0)
    ethernet_usable_gbps: float = camel("ethernetUsableGbps", ge=0)
    ethernet_is_estimate: bool = camel("ethernetIsEstimate", default=False)

    #: Of three things the monitor can give a desk (60 Hz, 10-bit colour, a
    #: USB 3 hub), the ones this cabling goes without, and how many.
    given_up: list[str] = camel("givenUp")
    cable_trade_offs: int = camel("cableTradeOffs", ge=0)

    #: Power Dell lists for the laptop on this cabling, W.
    laptop_charge_watts: int = camel("laptopChargeWatts", ge=0)
    #: The monitor's own draw, W, not counting what it passes to the laptop.
    wall_watts: float = camel("wallWatts", ge=0)
    elapsed_ms: int = camel("elapsedMs", ge=0)
    cycle_cost: int = camel("cycleCost", default=1)


class SettingRow(CamelModel):
    """One row of the prioritization table: a laptop's DisplayPort generation
    and one setting, by Dell's guide and by this twin's arithmetic."""

    id: str
    host: str
    host_label: str = camel("hostLabel")
    setting: str
    setting_label: str = camel("settingLabel")
    dp_lanes: int = camel("dpLanes")
    dp_gbps: float = camel("dpGbps")
    #: What Dell's guide lists.
    guide_refresh_hz: int = camel("guideRefreshHz")
    guide_bits: int = camel("guideBits")
    guide_usb: str = camel("guideUsb")
    #: The arithmetic at 60 Hz: share of the lanes at 8 and at 10 bits.
    share_8: float = camel("share8")
    share_10: float = camel("share10")
    fits_8: bool = camel("fits8")
    fits_10: bool = camel("fits10")
    #: Share of the lanes the mode the guide lists takes.
    share_listed: float = camel("shareListed")
    ethernet_gbps: float = camel("ethernetGbps")
    ethernet_is_estimate: bool = camel("ethernetIsEstimate")
    cable_trade_offs: int = camel("cableTradeOffs")


class ClockRow(CamelModel):
    """10 bits against two HBR3 lanes under one pixel clock."""

    id: str
    label: str
    clock_mhz: float = camel("clockMhz")
    gbps_8: float = camel("gbps8")
    gbps_10: float = camel("gbps10")
    share_8_two_lanes: float = camel("share8TwoLanes")
    share_10_two_lanes: float = camel("share10TwoLanes")
    share_10_four_lanes: float = camel("share10FourLanes")


class LinkResponse(CamelModel):
    trace: list[LinkState]
    viz: Viz | None = None
    settings: list[SettingRow]
    clocks: list[ClockRow]
    #: The estimate behind the USB 2.0 rows, Gb/s, and the signalling rate.
    usb2_estimate_gbps: float = camel("usb2EstimateGbps")
    usb2_signalling_gbps: float = camel("usb2SignallingGbps")
    ethernet_port_gbps: float = camel("ethernetPortGbps")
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
