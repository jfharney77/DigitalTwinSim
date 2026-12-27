"""Data models for the Dell PowerEdge R770AP digital twin.

Same conventions as the other twins: snake_case in Python, camelCase over
the wire. The subject is a 2U two-socket Xeon 6 6900-series server whose
24 DIMM slots are 24 memory channels, twelve a socket, one DIMM each. The
one idea is **the AP buys channels, not capacity**: bandwidth per socket
rises 1.5 times over the R770 and, because the cores grow with the
channels, bandwidth per core barely moves.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "dimm",        # a DIMM slot: on this board, every slot is its own channel
    "cpu",         # a Xeon 6 6900-series processor
    "riser",       # the PCIe Gen5 slots at the rear
    "storage",     # the front drive bays
    "boot",        # the BOSS-N1 boot device
    "network",     # the OCP 3.0 network cards
    "management",  # iDRAC10 on the DC-SCM card
    "cooling",     # the fans
    "power",       # a power supply
]

# Phases, in order.
MemoryPhase = Literal[
    "off",           # no memory installed
    "populate",      # slots filled channel by channel on both sockets
    "train",         # memory training: every channel at 6,400 MT/s
    "stream",        # a triad-like kernel on one core of socket 1
    "scale",         # cores added eight at a time, 8 to 128
    "mrdimm-ghost",  # the dashed counterfactual: MRDIMM 8800, not on Dell's page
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
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PopulateState(CamelModel):
    """One step of the trace, as pure data. The trace is a sequence of
    builds and runs, not a timeline, so it carries no clock."""

    step: int
    phase: MemoryPhase
    label: str
    description: str
    # Region ids lit at this step.
    active_regions: list[str]
    # The module the build uses: Dell's 3 TB over 24 slots.
    dimm_gb: int
    dimms_installed: int
    # Slot ids holding a DIMM, socket 1 then socket 2, channel A to L.
    slots: list[str]
    # Channels with a DIMM, both sockets; and on socket 1 alone.
    channels_populated: int
    channels_populated_per_socket: int
    # The most DIMMs on any one channel: 0 empty, and 1 at full population.
    # The board has one slot a channel, so it can never be 2.
    dimms_per_channel: int
    # The slot ledger: filled + empty = 24 on every step.
    slots_filled: int
    slots_empty: int
    slots_total: int
    capacity_gb: int
    # Memory speed, MT/s: Dell's 6,400 once trained, 0 before.
    bus_mts: int
    # Arithmetic peak on socket 1: channels x MT/s x 8 bytes.
    peak_gbps_per_socket: float
    # Peak on both sockets.
    peak_gbps_system: float
    # Peak per socket over the socket's 128 cores.
    gbps_per_core: float
    # The R770 twin's figure for the same quantity, for the hero counter.
    r770_gbps_per_core: float
    # gbps_per_core / r770_gbps_per_core: about 1.008, the AP's real gain per core.
    gbps_per_core_vs_r770: float
    # Cores running the triad-like kernel on socket 1; 0 outside the run.
    cores_active: int
    # ESTIMATE-based: delivered = min(cores x b_core, eta x peak).
    delivered_gbps: float
    # ESTIMATE-based: eta x peak, the most a memory-bound kernel reaches.
    sustained_ceiling_gbps: float
    # ESTIMATE-based: eta x peak / b_core.
    knee_cores: float
    # ESTIMATE-based roofline ridge, FLOP per byte.
    ridge_flop_per_byte: float
    # ILLUSTRATIVE: TDP x cores / 128 for socket 1.
    processor_watts: float
    # The dashed counterfactual: MRDIMM 8800, which Intel lists for the
    # 6980P and Dell's R770AP page does not. Zero except on that step.
    counterfactual: bool = False
    mrdimm_peak_gbps_per_socket: float = 0.0
    mrdimm_gbps_per_core: float = 0.0
    # UI dwell ticks; the steps that carry the lesson get more.
    cycle_cost: int = 1


class TableRow(CamelModel):
    """One line of the per-socket and per-core table (app/memory.py)."""

    id: str
    machine: str
    channels: int
    mts: int
    cores: int
    peak_gbps: float
    gbps_per_core: float
    # "twin", "sourced" or "counterfactual": a counterfactual row is drawn
    # dashed and is never a buyable option.
    basis: str
    note: str


class EstimateRow(CamelModel):
    name: str
    value: str
    why: str


class RoofLine(CamelModel):
    """One socket's roofline (app/memory.py: rooflines())."""

    id: str
    label: str
    cores: int
    channels: int
    mts: int
    # ESTIMATE: the all-core clock the flat part uses.
    clock_ghz: float
    flop_per_cycle: int
    # ESTIMATE-based: the flat part, GFLOP/s.
    peak_gflops: float
    # ESTIMATE-based: the slope, GB/s.
    sustained_gbps: float
    ridge_flop_per_byte: float
    basis: str


class Roofline(CamelModel):
    """The chart under the trace: two roofs and the dashed counterfactual."""

    title: str
    text: str
    estimate_note: str
    triad_flop_per_byte: float
    # ESTIMATE: the sustained share of peak bandwidth behind every slope.
    eta: float
    roofs: list[RoofLine]


class PopulateResponse(CamelModel):
    trace: list[PopulateState]
    # Optional drawing declarations (twinkit.viz).
    viz: Viz | None = None
    table: list[TableRow] = Field(default_factory=list)
    estimates: list[EstimateRow] = Field(default_factory=list)
    # The trace page's landing prose, leveled (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # The two parallel roofs (TI-111); beside the table, not in the trace.
    roofline: Roofline | None = None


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
