"""Data models for the Dell PowerEdge R6715 digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, dimmsInstalled, busMts,
bandwidthGbps, ...), so the React frontend can consume responses directly.
No field here camelizes ambiguously; check frontend/src/types.ts by hand if
you add one that does.

The subject is a 1U one-socket server: one AMD EPYC 9005 processor with
twelve DDR5 memory channels and two DIMM slots on each, 24 slots in all.
The one idea is **the second DIMM on a channel**: it doubles the capacity
the channel holds and lowers the speed the memory bus runs at. The trace is
a sequence of memory populations, not a timeline, so a state carries no
clock: each step is a build of the same server with more memory in it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "dimm",        # a white-tab DIMM slot: the first slot on its channel
    "mem",         # a black-tab DIMM slot: the second slot on its channel
    "cpu",         # the AMD EPYC 9005 processor
    "riser",       # the PCIe risers at the rear
    "storage",     # the front drive bays
    "boot",        # the BOSS boot device
    "network",     # the OCP network card
    "management",  # iDRAC, the baseboard management controller
    "cooling",     # the fan modules
    "power",       # a power supply
]

# Phases, in order. They are stages of filling the board, not of time.
PopulatePhase = Literal[
    "empty",     # no DIMM installed
    "filling",   # white-tab slots filling, one DIMM per channel, some channels empty
    "onedpc",    # twelve DIMMs: every channel has exactly one
    "odd",       # a thirteenth DIMM: a count Dell does not allow, and unbalanced
    "doubling",  # Dell's 16 and 20 DIMM builds: fewer channels, two DIMMs on each
    "twodpc",    # 24 DIMMs: every channel has two
    "denser",    # the same capacity from twelve larger DIMMs, one per channel
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ServerRegion(CamelModel):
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


class ChannelSlots(CamelModel):
    """One memory channel and the two slot regions on it, first slot first."""

    channel: str
    slot_ids: list[str]


class ServerAnatomy(CamelModel):
    """The server drawn as a block map. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ServerRegion]
    # The twelve channels, A to L, as pairs of slot region ids, and the region
    # every channel runs to (DCI-366: the map draws a lane along each).
    channels: list[ChannelSlots] = Field(default_factory=list)
    processor_region_id: str = ""
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PopulateState(CamelModel):
    """One step of the trace: one memory population, as pure data."""

    step: int
    phase: PopulatePhase
    label: str
    description: str
    # Region ids lit at this step: the slots holding a DIMM, and the
    # processor once it has memory.
    active_regions: list[str]
    # The module this build uses (one size per build: Dell supports no mixing).
    dimm_gb: int
    dimm_rank: str
    dimms_installed: int
    # Slot numbers holding a DIMM (A1 is 1 ... A24 is 24), in Dell's order.
    slots: list[int]
    # DIMMs on each of the twelve channels, in channel order A to L.
    channel_dimms: list[int]
    channels_populated: int
    channels_with_one: int
    channels_with_two: int
    # The slot ledger: first (white-tab) slots filled, second (black-tab)
    # slots filled and slots empty always sum to ``slots_total``.
    first_slots_filled: int
    second_slots_filled: int
    slots_empty: int
    slots_total: int
    capacity_gb: int
    # The speed the memory bus runs at, in millions of transfers a second;
    # 0 with no memory installed. One speed for the whole socket.
    bus_mts: int
    # Ceiling on memory bandwidth: populated channels x MT/s x 8 bytes.
    bandwidth_gbps: float
    # The same ceiling as a share of the twelve-DIMM build's, in percent.
    bandwidth_percent_of_peak: float
    # Every populated channel carries the same number of DIMMs.
    balanced: bool
    # The count and the slots are a population Dell's manual allows.
    dell_allowed: bool
    # UI dwell ticks; the steps that carry the lesson get more.
    cycle_cost: int = 1


class KitRow(CamelModel):
    """One module size from Dell's supported memory matrix, at both fills."""

    dimm_gb: int
    rank: str
    one_dpc_capacity_gb: int
    one_dpc_mts: int
    one_dpc_bandwidth_gbps: float
    two_dpc_capacity_gb: int
    two_dpc_mts: int
    two_dpc_bandwidth_gbps: float
    # Bandwidth given up by the second DIMM per channel, in percent.
    bandwidth_loss_percent: float
    # Dell's thermal matrix asks for high-performance fans with this module.
    needs_high_performance_fans: bool


class ContrastRow(CamelModel):
    """How one machine reaches the trace's capacity target."""

    id: str
    machine: str
    # The sibling twin to open, where there is one.
    twin_directory: str = ""
    twin_port: int = 0
    sockets: int
    channels: int
    how: str            # the build, in words
    capacity_gb: int    # 0 where Dell publishes no capacity
    mts: int
    bandwidth_gbps: float
    basis: str          # "sourced", "illustrative" or "unpublished"
    note: str


class PopulateResponse(CamelModel):
    trace: list[PopulateState]
    # Optional drawing declarations (twinkit.viz).
    viz: Viz | None = None
    # Every module size Dell lists, at 12 and at 24 DIMMs.
    kits: list[KitRow] = Field(default_factory=list)
    # The same capacity target on this machine and on two siblings.
    contrast_target_gb: int = 0
    contrast: list[ContrastRow] = Field(default_factory=list)
    # The trace page's landing prose, leveled (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class UpgradeStart(CamelModel):
    """The part-filled server an upgrade starts from."""

    count: int
    dimm_gb: int
    capacity_gb: int
    bus_mts: int
    bandwidth_gbps: float
    needs_hpr_fans: bool
    slots: list[int]


class UpgradeOption(CamelModel):
    """One Dell-allowed build, seen from the starting server."""

    id: str             # "<count>x<dimm_gb>"
    count: int
    dimm_gb: int
    capacity_gb: int
    # Modules: kept + bought is the new count; kept + pulled is the old one.
    kept: int
    bought: int
    pulled: int
    # Kept modules that have to change slot.
    moved: int
    bus_mts: int
    bandwidth_gbps: float
    # Against the starting build, in percent.
    bandwidth_change_percent: float
    needs_hpr_fans: bool
    # The new build's slots, split three ways: a module that stays put, a
    # kept module moved in, and a bought one.
    kept_slots: list[int]
    moved_slots: list[int]
    new_slots: list[int]


class UpgradePlan(CamelModel):
    start: UpgradeStart
    # 0 when no target was asked for: every allowed build is listed.
    target_gb: int
    options: list[UpgradeOption]
    # Set only when no build reaches the target.
    sentence: str = ""
    counts: list[int]
    sizes_gb: list[int]


class UpgradeNotes(CamelModel):
    """The upgrade planner's prose, leveled (``upgrade_notes.py``)."""

    intro_title: str
    intro: str
    bandwidth_note: str
    moving_note: str
    reading_note: str


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to the product; spell
    # out Dell and AMD jargon on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Regions this category lives in (ids from anatomy.py).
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
