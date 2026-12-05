"""Data models for the PowerEdge XR8720t digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, timingLocked, fronthaulLinksUp,
sectorsOnAir, unsyncedSectors, acceleratorCards, serversPerSite, ...), so the
React frontend can consume responses directly. Field names here avoid
embedded digits and acronyms on purpose (``phy_running``, not
``layer1_running``), so none camelizes ambiguously and no explicit alias is
needed. If you add one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the Dell PowerEdge XR8720t: a half-width 2U compute sled for
the XR8000r chassis, carrying one Intel Xeon 6 SoC with integrated vRAN
Boost, up to 24 SFP28 ports on its front face, and timing connectors beside
them. Dell calls it the first single-server solution for Cloud RAN. The
anatomy draws one sled; the trace is the bring-up of a cell site whose
distributed unit (DU) is that sled.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "timing",       # front SMA connectors: ePPS in/out, optional GNSS antenna
    "nic",          # two DSFF OCP NIC 3.0 cards, 8 x SFP28 each
    "ports",        # the 8 embedded SFP28 ports
    "mgmt",         # iDRAC and the front management ports
    "cores",        # the Xeon 6 SoC's processor cores
    "accelerator",  # Intel vRAN Boost, inside the SoC package
    "memory",       # two banks of four DDR5 slots
    "storage",      # internal M.2 NVMe drives
    "cooling",      # four fan modules at the rear of the sled
    "power",        # DC input from the chassis's shared supplies
]

#: The kinds that make up the SoC package. The frontend outlines them as one
#: part, and the anatomy tests check the accelerator sits inside that outline.
SOC_KINDS = frozenset({"cores", "accelerator"})

#: The kinds that carry SFP28 cages. Radio (fronthaul) and transport links
#: land on these and nowhere else.
PORT_KINDS = frozenset({"ports", "nic"})

# Cell-site bring-up phases, in order. Timing comes before any radio link is
# used and before any sector transmits.
CellSitePhase = Literal[
    "off",        # sled seated in the chassis, no DC
    "power",      # -48 V DC applied: iDRAC wakes on standby power
    "boot",       # main power, memory training, then the OS and DU software
    "timing",     # the sled's clock locks to the network timing source
    "fronthaul",  # the links to the radios come up
    "layer1",     # the DU's layer-1 software starts on the cores and vRAN Boost
    "onair",      # sectors transmit
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class SledRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class SledAnatomy(CamelModel):
    """The sled floorplan, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[SledRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class CellSiteState(CamelModel):
    """One step of the cell-site bring-up; pure data the renderer consumes."""

    step: int
    phase: CellSitePhase
    label: str
    description: str
    # Region ids in the anatomy lit up at this step.
    active_regions: list[str]
    # DC drawn by the sled from the chassis supplies (illustrative watts).
    power_watts: int = Field(ge=0)
    # Fan duty, 0-100 (illustrative).
    fan_percent: int = Field(ge=0, le=100)
    # Processor cores running, 0 then all of them.
    cores_online: int = Field(ge=0)
    # True once the sled's clock is locked in frequency (SyncE) and in phase
    # and time (PTP) to the network timing source.
    frequency_locked: bool
    timing_locked: bool
    # Radio links up on the front SFP28 ports.
    fronthaul_links_up: int = Field(ge=0)
    # True once the DU's layer-1 (physical layer) software is running.
    phy_running: bool
    # Sectors transmitting. The count is illustrative, not a Dell figure.
    sectors_on_air: int = Field(ge=0)
    # Sectors transmitting while the clock is not locked. Exists to be zero.
    unsynced_sectors: int = Field(ge=0)
    # Fitted cards whose job is layer-1 acceleration. Exists to be zero: the
    # accelerator is inside the processor. Counted from the fitted-card list.
    accelerator_cards: int = Field(ge=0)
    # Sleds this site needs, computed from its demand and one sled's capacity.
    # Exists to be one.
    servers_per_site: int = Field(ge=1)
    # Illustrative wall-clock seconds since DC was applied.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (timing lock) gets more.
    cycle_cost: int = 1


class SiteArithmetic(CamelModel):
    """The numbers ``servers_per_site`` is computed from, served so the UI
    can show the sum instead of asking to be believed."""

    sectors: int
    fronthaul_ports_needed: int
    transport_ports_needed: int
    ports_needed: int
    cores_needed: int
    sled_ports: int
    sled_cores: int
    servers_per_site: int
    # The same site on the sled Dell compares against ("double the ports and
    # more than double the cores"); Dell does not name it.
    previous_ports: int
    previous_cores: int
    previous_servers_per_site: int
    # The same site on the 40-core (HCC) processor option.
    hcc_cores: int
    hcc_servers_per_site: int
    note: str


class CellSiteResponse(CamelModel):
    trace: list[CellSiteState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    arithmetic: SiteArithmetic | None = None
    # The landing page's prose, leveled like every other block of text in
    # the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product;
    # spell out telecom jargon (DU, fronthaul, PTP, SyncE, ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category slots into (ids from anatomy.py).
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
    narrative: list[str]  # paragraphs
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)
