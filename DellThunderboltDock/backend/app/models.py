"""Data models for the Dell Pro Thunderbolt 5 Smart Dock (SD25TB5) twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, cablesToHost, contractWatts,
linkDownGbps, ...), so the React frontend can consume responses directly.

Alias gotcha (see CLAUDE.md): the hero counter and every field whose
camelCase could be guessed two ways carries an explicit ``camel(...)`` alias,
so a change to the alias generator cannot silently rename it. Checked by hand
against ``frontend/src/types.ts``.

The subject is the life of one plug-in, not a power-on: a laptop is attached
to the dock by a single cable, and everything it then gets (watts, displays,
USB, PCIe, Ethernet) is the outcome of negotiations carried on that cable.
The hero counter ``cablesToHost`` exists to be 1: once the cable is in, it
never becomes two, whatever is added downstream.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    "host",        # the laptop at the other end of the cable
    "cable",       # the one attached host cable
    "pd",          # USB Power Delivery controller: runs the power handshake
    "router",      # Thunderbolt 5 / USB4 router: trains the link, owns the tunnels
    "power",       # the dock's power stage: adapter DC in, host and port rails out
    "adapter",     # the 330 W AC adapter at the wall
    "display",     # the four display outputs
    "usb",         # the USB hub and its five USB ports
    "downstream",  # the two downstream Thunderbolt 5 ports
    "network",     # 2.5 GbE
    "management",  # dock controller + Wi-Fi radio: the "smart" part
    "cooling",     # the fan
]

# The plug-in, in order. Phases never regress.
DockPhase = Literal[
    "idle",      # dock on mains power, no host attached
    "attach",    # cable in; the CC wires find the attach and the orientation
    "vsafe",     # 5 V first: the default before any contract
    "contract",  # USB PD: 100 W, then EPR 240 W, then Dell's step to 300 W
    "link",      # the Thunderbolt 5 link trains: 80 Gb/s each way
    "tunnels",   # DisplayPort, USB 3 and PCIe tunnels open on the one link
    "displays",  # monitors light; a third one turns on Bandwidth Boost
    "network",   # Ethernet up, with the laptop's own MAC address
    "steady",    # everything running on one cable
]

# How far the power handshake has got.
PdMode = Literal["none", "default-5v", "spr", "epr", "dell-extended"]

# Which kind of laptop is on the cable (for the contrast table).
HostClass = Literal[
    "dell-300", "epr-48v", "epr-36v", "epr-28v", "spr-20v",
    "wd25-dell", "wd25-other",  # DCI-202, served only for ?model=wd25
]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class DockRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which side of the picture the region belongs to: "host", "cable",
    # "dock" or "wall". The renderer outlines the dock from this field.
    zone: str = "dock"
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class DockAnatomy(CamelModel):
    """The plug-in map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[DockRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class DockState(CamelModel):
    """One moment of the plug-in; pure data the renderer consumes."""

    step: int
    phase: DockPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]

    # The hero counter: cables between the laptop and the dock. 0 before the
    # attach, 1 from then on, never 2.
    cables_to_host: int = camel("cablesToHost", ge=0, le=1)

    # The power contract in force: a ceiling, not a draw. Volts and amps are
    # None where they are not published (Dell's step beyond 240 W).
    pd_mode: PdMode = camel("pdMode")
    contract_volts: float | None = camel("contractVolts", default=None)
    contract_amps: float | None = camel("contractAmps", default=None)
    contract_watts: float = camel("contractWatts")

    # The power ledger, closed on every step:
    #   adapter_watts == host_watts + downstream_watts + dock_watts
    adapter_watts: float = camel("adapterWatts")
    host_watts: float = camel("hostWatts")
    downstream_watts: float = camel("downstreamWatts")
    # The dock's own electronics plus conversion loss: the only part of the
    # adapter's output that becomes heat inside the dock.
    dock_watts: float = camel("dockWatts")

    # The bandwidth ledger. Link capacity host-to-dock ("down") and
    # dock-to-host ("up"); 0/0 before the link trains, 80/80 after, 120/40
    # with Bandwidth Boost.
    link_down_gbps: float = camel("linkDownGbps")
    link_up_gbps: float = camel("linkUpGbps")
    bandwidth_boost: bool = camel("bandwidthBoost")
    # What the tunnels carry host-to-dock.
    display_gbps: float = camel("displayGbps")
    usb_gbps: float = camel("usbGbps")
    pcie_gbps: float = camel("pcieGbps")
    ethernet_gbps: float = camel("ethernetGbps")
    # display + usb + pcie + ethernet: must fit in link_down_gbps.
    tunnelled_gbps: float = camel("tunnelledGbps")
    # Everything flowing dock-to-host: must fit in link_up_gbps.
    upstream_gbps: float = camel("upstreamGbps")

    displays_lit: int = camel("displaysLit", ge=0, le=4)
    ethernet_mbps: int = camel("ethernetMbps", ge=0)

    # Illustrative clock, milliseconds since the dock was idle.
    elapsed_ms: int = camel("elapsedMs", ge=0)
    # UI dwell ticks; the stage you actually wait for gets the most.
    cycle_cost: int = 1


class HostContract(CamelModel):
    """What one class of laptop gets from the same dock, at the same load."""

    host: HostClass
    label: str
    pd_mode: PdMode = camel("pdMode")
    contract_volts: float | None = camel("contractVolts", default=None)
    contract_amps: float | None = camel("contractAmps", default=None)
    contract_watts: float = camel("contractWatts")
    # The laptop's demand in the comparison, and what the contract lets through.
    demand_watts: float = camel("demandWatts")
    delivered_watts: float = camel("deliveredWatts")
    # demand - delivered: the laptop covers it from its battery or by slowing.
    shortfall_watts: float = camel("shortfallWatts")
    adapter_watts: float = camel("adapterWatts")
    basis: str


class DockResponse(CamelModel):
    trace: list[DockState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    adapter_rating_watts: float
    downstream_budget_watts: float
    contracts: list[HostContract]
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


# --- DCI-202: the WD25, the USB-C sibling. Served only for ?model=wd25, so the
# Thunderbolt answer carries no new keys. ----------------------------------

DockModel = Literal["sd25tb5", "wd25"]


class Wd25State(DockState):
    """One moment of the WD25's plug-in: the same ledgers, plus what the
    lanes are doing."""

    # DisplayPort lanes the cable is carrying: 0 before Alt Mode, then 2.
    dp_lanes: int = camel("dpLanes", ge=0, le=4)
    # What the lit screens reserve, and what the lanes can give to streams.
    stream_gbps: float = camel("streamGbps")
    stream_budget_gbps: float = camel("streamBudgetGbps")
    # Why the last request was refused; empty where nothing was.
    refused: str = ""


class DisplayFitRow(CamelModel):
    screens: int
    mode: str
    timing: str
    dsc: bool
    pixel_clock_mhz: float = camel("pixelClockMhz")
    need_gbps: float = camel("needGbps")
    fits_two_lanes: bool = camel("fitsTwoLanes")
    fits_four_lanes: bool = camel("fitsFourLanes")
    # What Dell's table says about the row.
    dell: str


class Wd25Response(DockResponse):
    trace: list[Wd25State]
    model: DockModel = "wd25"
    modes: list[DisplayFitRow] = Field(default_factory=list)
    stream_budget_gbps: float = camel("streamBudgetGbps", default=0.0)
    dsc_ratio: float = camel("dscRatio", default=3.0)
    notes: list[str] = Field(default_factory=list)


class ScreenPreview(CamelModel):
    """The link with a chosen number of 4K 120 Hz screens lit (TI-025)."""

    screens: int
    link_mode: Literal["symmetric", "boost"]
    link_down_gbps: float
    link_up_gbps: float
    display_gbps: float
    usb_gbps: float
    ethernet_gbps: float
    ceiling_gbps: float


class StepCeiling(CamelModel):
    step: int
    ceiling_gbps: float
    down_free_gbps: float
    up_free_gbps: float


class DriveBudget(CamelModel):
    """``GET /api/drive-budget``: what is left for an external drive."""

    pcie_limit_gbps: float
    stream_gbps: float
    screens: list[ScreenPreview]
    steps: list[StepCeiling]
    order_note: str
    stream_note: str
    reserve_note: str
    price_note: str
