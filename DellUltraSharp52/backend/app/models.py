"""Data models for the Dell UltraSharp 52 Thunderbolt Hub Monitor (U5226KW) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, docksOnDesk, pixelsAssigned,
kvmOwner, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): every state field carries an explicit
``camel(...)`` alias, so a change to the alias generator cannot silently rename
one. Checked by hand against ``frontend/src/types.ts``.

The subject is a desk, not a power-on: up to four computers are plugged into
one monitor, each is given its own rectangle of the one panel, and one
keyboard and mouse are switched between them. The hero counters
``docksOnDesk`` and ``extraMonitors`` exist to be 0, and the pixel ledger
``pixelsAssigned`` equals the panel's pixel count whenever anything is shown.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "source",       # a computer on the desk
    "cable",        # the one Thunderbolt cable: power, video and USB together
    "videolink",    # a video-only cable (DisplayPort or HDMI)
    "usblink",      # a USB-C upstream cable: the KVM's path back to that computer
    "thunderbolt",  # the monitor's Thunderbolt 4 upstream port, with power delivery
    "videoin",      # a DisplayPort or HDMI input
    "usbup",        # a USB-C upstream (data) port
    "scaler",       # input selection, picture-by-picture, iMST
    "kvm",          # the USB switch that moves the keyboard between computers
    "panel",        # one rectangle of the one LCD panel
    "backlight",    # the LCD's backlight: one light behind every region
    "hub",          # downstream USB ports
    "peripheral",   # the one keyboard and mouse
    "network",      # 2.5 Gb Ethernet
    "sensor",       # the ambient light sensor (U3225QE)
    "power",        # the monitor's internal power supply
]

# The desk filling up, in order. Phases never regress.
DeskPhase = Literal[
    "standby",  # monitor on mains, nothing connected
    "attach",   # first laptop: one Thunderbolt cable, power contract
    "display",  # the whole panel lights for that laptop
    "hub",      # keyboard, mouse, webcam and Ethernet reach it through the cable
    "second",   # a desktop is connected: a video cable and a USB cable
    "split",    # picture-by-picture: the panel becomes two regions
    "kvm",      # the keyboard and mouse move to the second computer
    "four",     # two more computers; the panel becomes four regions
    "chain",    # U3225QE: a second screen on the Thunderbolt downstream port
    "roam",     # the keyboard moves again; power stays where it was
    "steady",   # a working desk: one monitor, no dock, one keyboard
]

# How the panel is partitioned: columns x rows.
Layout = Literal["none", "1x1", "2x1", "2x2"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class DeskRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which part of the picture the region belongs to: "desk", "cable" or
    # "monitor". The renderer outlines the monitor from this field.
    zone: str = "monitor"
    photo: Photo | None = None


class Wire(CamelModel):
    """A connection between two regions, as data. ``path`` is what it carries:
    "power", "video", "usb" or "all" (the Thunderbolt cable)."""

    a: str
    b: str
    path: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class DeskAnatomy(CamelModel):
    """The desk map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DeskRegion]
    wires: list[Wire] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SourceState(CamelModel):
    """One computer's share of the monitor at one moment."""

    id: str
    label: str
    # Which input it is on: "thunderbolt", "displayport" or "hdmi".
    input: str
    connected: bool
    shown: bool
    # Cables from this computer to the monitor: 1 on Thunderbolt, 2 otherwise.
    cables: int = camel("cables", ge=0, le=2)
    # The rectangle of the panel it owns, in pixels (0 when not shown).
    region_width_px: int = camel("regionWidthPx", ge=0)
    region_height_px: int = camel("regionHeightPx", ge=0)
    pixels: int = camel("pixels", ge=0)
    # Uncompressed stream for that rectangle at the panel's refresh rate, and
    # what this input's link can carry. Blanking is ignored.
    raw_gbps: float = camel("rawGbps", ge=0)
    link_gbps: float = camel("linkGbps", ge=0)
    # raw / link when raw exceeds the link, else 1.0: the least compression
    # that would make the stream fit.
    compression_needed: float = camel("compressionNeeded", ge=1)
    has_keyboard: bool = camel("hasKeyboard")
    # Watts this computer takes from the monitor. Only the Thunderbolt port
    # delivers power.
    charge_watts: float = camel("chargeWatts", ge=0)


class DeskState(CamelModel):
    """One moment of the desk; pure data the renderer consumes."""

    step: int
    phase: DeskPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str] = camel("activeRegions")

    # The hero counters. A dock between a laptop and this desk, and a monitor
    # beyond the one. On the 52-inch desk both exist to be 0; the 32-inch desk
    # daisy-chains a second screen, and says so.
    docks_on_desk: int = camel("docksOnDesk", ge=0, le=0)
    extra_monitors: int = camel("extraMonitors", ge=0, le=1)
    keyboards_on_desk: int = camel("keyboardsOnDesk", ge=0, le=1)

    # What the same computers would need on a conventional desk: a monitor
    # per computer shown, a dock per laptop, a keyboard per computer.
    cf_monitors: int = camel("cfMonitors", ge=0)
    cf_docks: int = camel("cfDocks", ge=0)
    cf_keyboards: int = camel("cfKeyboards", ge=0)

    sources_connected: int = camel("sourcesConnected", ge=0, le=4)
    sources_shown: int = camel("sourcesShown", ge=0, le=4)
    layout: Layout
    # The honest cost: 1 cable for the Thunderbolt computer, 2 for each other.
    cables_to_monitor: int = camel("cablesToMonitor", ge=0)

    # The pixel ledger: the sum of every shown region. Equals the panel's
    # pixel count whenever anything is shown, and 0 otherwise.
    pixels_assigned: int = camel("pixelsAssigned", ge=0)
    # Which source owns each panel rectangle on the map (region id -> source id).
    region_owners: dict[str, str] = camel("regionOwners", default_factory=dict)

    # Which computer the keyboard, mouse and hub ports belong to right now.
    kvm_owner: str | None = camel("kvmOwner", default=None)

    # Power. The contract is a ceiling on the Thunderbolt port; the ledger is
    #   wall_watts == display_watts + host_watts + downstream_watts + loss_watts
    pd_contract_watts: float = camel("pdContractWatts", ge=0)
    display_watts: float = camel("displayWatts", ge=0)
    host_watts: float = camel("hostWatts", ge=0)
    downstream_watts: float = camel("downstreamWatts", ge=0)
    loss_watts: float = camel("lossWatts", ge=0)
    wall_watts: float = camel("wallWatts", ge=0)

    sources: list[SourceState]

    # Illustrative clock, milliseconds since the monitor was in standby.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the stage you actually wait for gets the most.
    cycle_cost: int = camel("cycleCost", default=1)


class LayoutRow(CamelModel):
    """One way of cutting the panel, and what each piece then is."""

    layout: str
    label: str
    regions: int
    region_width_px: int = camel("regionWidthPx")
    region_height_px: int = camel("regionHeightPx")
    pixels_each: int = camel("pixelsEach")
    pixels_total: int = camel("pixelsTotal")
    # The piece's diagonal at the panel's pixel density, in inches.
    diagonal_inches: float = camel("diagonalInches")
    raw_gbps: float = camel("rawGbps")
    # Least compression needed to carry one piece on DisplayPort 1.4 (HBR3).
    dp14_compression: float = camel("dp14Compression")
    basis: str


class DeskResponse(CamelModel):
    trace: list[DeskState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    panel_width_px: int
    panel_height_px: int
    panel_pixels: int
    refresh_hz: int
    pd_watts: float
    max_wall_watts: float
    layouts: list[LayoutRow]
    intro_title: str = ""
    intro: str = ""


class PowerPart(CamelModel):
    id: str
    label: str
    watts: float


class MonitorFigure(CamelModel):
    """One published figure and where it came from."""

    field: str
    says: str
    source: str
    url: str | None = None


class MonitorInfo(CamelModel):
    """One of the desks the twin can draw (``GET /api/monitors``)."""

    id: str
    name: str
    short: str
    diagonal_inches: float
    width_px: int
    height_px: int
    refresh_hz: int
    operating_watts: float
    max_watts: float
    standby_watts: float
    pd_up_watts: float
    pd_down_watts: float
    watts_per_megapixel: float
    max_over_typical: float
    max_less_passed_on_watts: float
    #: The maximum in four parts that sum to it exactly.
    power_split: list[PowerPart]
    active_gbps_full_panel: float
    dp14_gbps: float
    figures: list[MonitorFigure] = Field(default_factory=list)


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


# --- the viewer (TI-026): backend/app/viewing.py ------------------------------


class EdgeView(CamelModel):
    """The outermost column as the eye sees it."""

    x_mm: float
    z_mm: float
    azimuth_deg: float
    range_mm: float
    incidence_deg: float
    width_ratio: float
    height_ratio: float


class RegionView(CamelModel):
    """One region's apparent character size, relative to the panel's centre."""

    label: str
    first_column_px: int
    last_column_px: int
    mean_width_ratio: float
    mean_height_ratio: float
    worst_width_ratio: float
    worst_height_ratio: float
    from_x_mm: float
    from_z_mm: float
    to_x_mm: float
    to_z_mm: float


class LayoutView(CamelModel):
    layout: str
    regions: list[RegionView]


class ScreenView(CamelModel):
    radius_mm: float | None
    field_deg: float
    edge: EdgeView
    #: The panel from above, as (across, towards the viewer) points.
    outline: list[list[float]]
    layouts: list[LayoutView]


class SeatView(CamelModel):
    distance_mm: float
    screen: ScreenView
    flat: ScreenView | None


class ViewingResponse(CamelModel):
    monitor: str
    default_distance_mm: int
    width_mm: float
    radius_is_assumed: bool
    intro: str
    shape_note: str
    assumption: str
    seat: SeatView
    seats: list[SeatView]
