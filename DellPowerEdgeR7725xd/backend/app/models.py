"""Data models for the Dell PowerEdge R7725xd digital twin.

snake_case in Python, camelCase over the wire. The subject is a 2U
two-socket storage server: AMD EPYC 9005, 24 front U.2 Gen5 NVMe drives and
no RAID controller. The one idea is **the drives outrun the wire**: the
binding limit of a storage node is its network, and the spare drive bandwidth
is what a rebuild spends without touching it.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "storage",     # one front U.2 drive bay
    "cooling",     # the fan modules
    "cpu",         # an AMD EPYC 9005 processor
    "dimm",        # a processor's DDR5 slots
    "network",     # a network card, or the OCP card
    "riser",       # the other x16 slots
    "boot",        # the BOSS boot device
    "management",  # iDRAC
    "power",       # a power supply
]

Phase = Literal["idle", "client-burst", "saturate", "drive-fail", "rebuild", "steady"]
IngestPhase = Literal["idle", "write-burst", "wire-full", "steady"]


class Photo(CamelModel):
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


class BandwidthState(CamelModel):
    """One step of the trace: the ledger of gigabytes a second (decimal)."""

    step: int
    phase: Phase
    label: str
    description: str
    active_regions: list[str]
    failed_regions: list[str]
    healthy_drives: int
    # What clients take from this node.
    client_gbps: float
    # Drives: being read now, and the most the healthy drives could read.
    drive_read_gbps: float
    drive_side_gbps: float
    # PCIe drive links: bytes crossing them now (reads plus rebuilt data
    # written back), and their ceiling.
    pcie_gbps: float
    pcie_ceiling_gbps: float
    # The network: bytes on it now, and its ceiling.
    wire_gbps: float
    wire_ceiling_gbps: float
    # Data rebuilt a second, and how much of the rebuild is on the network.
    rebuild_gbps: float
    rebuild_gbps_on_wire: float
    # Drive bandwidth nobody is using.
    headroom_gbps: float
    # drive_side_gbps over wire_ceiling_gbps.
    drive_to_wire_ratio: float
    rebuilt_percent: float
    elapsed_seconds: int
    cycle_cost: int = 1


class LaneReading(CamelModel):
    id: str
    statement: str


class LaneQuestion(CamelModel):
    """The lane gap, as an open question. Nothing here is a topology."""

    drive_lanes: int
    slot_lanes: int
    asked: int
    offered: int
    short: int
    decided: bool
    statement: str
    readings: list[LaneReading]


class Layout(CamelModel):
    id: str
    name: str
    drives: int
    drive_side_gbps: float
    wire_gbps: float
    ratio: float
    basis: str


class RebuildChoice(CamelModel):
    id: str
    name: str
    rebuild_gbps: float
    on_wire_gbps: float
    client_gbps: float
    hours: float


class BandwidthResponse(CamelModel):
    trace: list[BandwidthState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""
    lanes: LaneQuestion
    layouts: list[Layout]
    rebuilds: list[RebuildChoice]
    threshold_gbps: float  # per-drive rate below which the ratio is under 3
    threshold_note: str


class ScenarioInfo(CamelModel):
    id: str
    name: str
    summary: str
    hero_metric: str
    basis: str
    sources: list[SourceLink] = Field(default_factory=list)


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


class IngestState(CamelModel):
    """One step of the write trace, GB/s (decimal). ``wire_*`` is the network
    the clients use; ``replica_net_*`` is the second network, when there is
    one, and 0 when the copies share the first."""

    step: int
    phase: IngestPhase
    label: str
    description: str
    active_regions: list[str]
    failed_regions: list[str]
    # What clients write to this node.
    client_write_gbps: float
    # Peers' copies this node receives (and, balanced, sends).
    replica_gbps: float
    wire_in_gbps: float
    wire_out_gbps: float
    replica_net_in_gbps: float
    replica_net_out_gbps: float
    wire_ceiling_gbps: float
    # Bytes written to this node's drives: its own copy and its peers'.
    drive_write_gbps: float
    drive_write_ceiling_gbps: float
    drive_write_percent: float
    elapsed_seconds: int
    cycle_cost: int = 1


class WriteCeiling(CamelModel):
    """One protection scheme's client write ceiling on a node."""

    id: str
    name: str
    shared_gbps: float
    separate_gbps: float


class IngestResponse(CamelModel):
    kind: Literal["ingest"] = "ingest"
    trace: list[IngestState]
    viz: Viz | None = None
    intro_title: str
    intro: str
    copies: int
    network: str
    read_ceiling_gbps: float
    write_ceiling_gbps: float
    ceilings: list[WriteCeiling]
    path_note: str
    drive_note: str
