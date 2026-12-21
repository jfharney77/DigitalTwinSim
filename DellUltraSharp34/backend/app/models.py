"""Data models for the Dell UltraSharp 34 Curved Thunderbolt Hub Monitor
(U3425WE) twin: two of them on one Thunderbolt 4 cable.

snake_case in Python, camelCase over the wire (``twinkit.models.CamelModel``).
The hero counter is ``cablesToLaptop``, which exists to be 1. The cost is
``leftForDataGbps``: what the two pictures leave of the cable for the hub.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "client",       # the laptop
    "thunderbolt",  # a Thunderbolt cable or port
    "hub",          # the monitor's USB hub
    "network",      # the 2.5GbE port and the network behind it
    "drive",        # a USB drive on the hub
    "scaler",       # the part that drives a panel
    "panel",        # an LCD panel
    "power",        # a power supply
]

ChainPhase = Literal[
    "standby",
    "one",
    "hub",
    "chain",
    "squeeze",
    "split",
    "charge",
    "usbc_host",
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


class ChainState(CamelModel):
    """One moment on the desk: what rides the one cable to the laptop."""

    step: int
    phase: ChainPhase
    label: str
    description: str
    active_regions: list[str] = camel("activeRegions")

    #: "thunderbolt" or "usb-c": what the laptop's port is.
    host: str
    #: Cables between the laptop and the desk. Counted from the map's wires.
    cables_to_laptop: int = camel("cablesToLaptop", ge=0)
    #: Displays the laptop sees (a split panel counts as two).
    displays_seen: int = camel("displaysSeen", ge=0)

    #: Refresh rate of each monitor's picture; 0 when it shows none.
    panel_a_hz: int = camel("panelAHz", ge=0)
    panel_b_hz: int = camel("panelBHz", ge=0)
    bits_per_colour: int = camel("bitsPerColour", ge=0)
    #: Each picture's uncompressed rate, Gb/s (pixel clock x 3 x bits).
    panel_a_gbps: float = camel("panelAGbps", ge=0)
    panel_b_gbps: float = camel("panelBGbps", ge=0)
    streams_gbps: float = camel("streamsGbps", ge=0)
    #: What each picture's DisplayPort connection reserves on the cable, Gb/s.
    reserved_a_gbps: float = camel("reservedAGbps", ge=0)
    reserved_b_gbps: float = camel("reservedBGbps", ge=0)
    reserved_gbps: float = camel("reservedGbps", ge=0)
    #: "n/a" (no second monitor plugged in), "yes" or "no" (Dell's guide).
    secondary_supported: str = camel("secondarySupported")

    #: The cable's rate in each direction, Gb/s.
    link_gbps: float = camel("linkGbps", ge=0)
    #: The cable less what the pictures reserve: an upper bound for the hub.
    left_for_data_gbps: float = camel("leftForDataGbps", ge=0)
    #: What the hub's devices ask to send to the laptop, and what they get.
    hub_asked_gbps: float = camel("hubAskedGbps", ge=0)
    hub_delivered_gbps: float = camel("hubDeliveredGbps", ge=0)
    ethernet_gbps: float = camel("ethernetGbps", ge=0)
    usb_copy_gbps: float = camel("usbCopyGbps", ge=0)

    #: Watts the monitor sends the laptop, and the first monitor's own draw.
    power_delivery_w: float = camel("powerDeliveryW", ge=0)
    monitor_w: float = camel("monitorW", ge=0)
    #: Their sum: the least the first monitor draws from the wall.
    wall_at_least_w: float = camel("wallAtLeastW", ge=0)

    elapsed_ms: int = camel("elapsedMs", ge=0)
    cycle_cost: int = camel("cycleCost", default=1)


class GuideRow(CamelModel):
    """One row of the daisy-chain table in Dell's user's guide, with what each
    of the two models predicts for it."""

    id: str
    host: str
    host_label: str = camel("hostLabel")
    second_cable: str = camel("secondCable")
    #: Dell's cells, in the guide's words.
    primary: str
    secondary: str
    tunnel_predicts: str = camel("tunnelPredicts")
    mst_predicts: str = camel("mstPredicts")
    tunnel_agrees: bool = camel("tunnelAgrees")
    mst_agrees: bool = camel("mstAgrees")


class StreamRow(CamelModel):
    """One picture timing: its rate, and what two of them reserve."""

    id: str
    label: str
    refresh_hz: int = camel("refreshHz")
    bits_per_colour: int = camel("bitsPerColour")
    clock_mhz: float = camel("clockMhz")
    stream_gbps: float = camel("streamGbps")
    #: The smallest DisplayPort connection that carries it, and its rate.
    connection: str
    reserved_gbps: float = camel("reservedGbps")
    #: Two such connections against the 40 Gb/s cable.
    two_reserved_gbps: float = camel("twoReservedGbps")
    two_fit: bool = camel("twoFit")
    #: Whether Dell's guide lists this depth and rate; "" when it has no row.
    guide_says: str = camel("guideSays")


class ModelPick(CamelModel):
    """Which model of the chain reproduces Dell's table."""

    chosen: str
    tunnel_rows_agree: int = camel("tunnelRowsAgree")
    mst_rows_agree: int = camel("mstRowsAgree")
    rows: int
    reason: str


class PowerLedger(CamelModel):
    monitor_w: float = camel("monitorW")
    laptop_w: float = camel("laptopW")
    thunderbolt_down_w: float = camel("thunderboltDownW")
    usb_c_down_w: float = camel("usbCDownW")
    listed_w: float = camel("listedW")
    max_w: float = camel("maxW")
    unlisted_w: float = camel("unlistedW")


class ChainResponse(CamelModel):
    trace: list[ChainState]
    viz: Viz | None = None
    guide: list[GuideRow]
    streams: list[StreamRow]
    model: ModelPick
    power: PowerLedger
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
