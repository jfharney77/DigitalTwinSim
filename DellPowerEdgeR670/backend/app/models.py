"""Data models for the Dell PowerEdge R670 digital twin.

snake_case in Python, camelCase over the wire. The subject is the PCIe lane
budget: every drive, slot and OCP card rides one processor's lanes, and a
remote read crosses between the processors when the drive and the network
card are on different ones.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "cpu",         # an Intel Xeon 6 processor
    "dimm",        # a bank of DDR5 DIMM slots
    "storage",     # an E3.S drive bay
    "riser",       # a PCIe slot on a riser
    "network",     # an OCP 3.0 slot
    "link",        # the UPI links between the processors
    "management",  # iDRAC
    "fan",         # the fan wall
    "power",       # a power supply
]

# Phases, in order: building the order, then running it.
LanePhase = Literal[
    "pick-chassis",
    "pick-riser",
    "pick-cpus",
    "map-lanes",
    "verdict",
    "run-read",
    "add-second-nic",
    "stripe-both",
    "done",
]

# Where the data of a remote read sits relative to the cards (engine.PLACEMENTS).
Placement = Literal["striped", "aligned", "local"]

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


Basis = Literal["sourced", "third-party", "illustrative", "unpublished"]


class Device(CamelModel):
    """One PCIe endpoint position and the processor whose lanes it rides."""

    id: str                      # region id: "bay-07", "slot-1", "ocp-a", ...
    kind: Literal["nvme", "slot", "ocp"]
    label: str
    lanes: int
    socket: int | None           # 0 or 1, Dell's numbering; None = not published
    socket_basis: Basis          # where the socket assignment comes from
    lanes_basis: Basis
    # The twin's placement where Dell publishes none (drives split evenly);
    # equal to ``socket`` where the socket is known.
    assumed_socket: int


class SocketLoad(CamelModel):
    socket: int
    supply: int                  # PCIe lanes the processor provides
    demand_known: int            # lanes of devices whose socket is published
    demand: int                  # with the twin's placement of the drives
    spare: int                   # supply - demand


class LaneState(CamelModel):
    """One step of the trace: an order, its lane map, and (once running)
    where the bytes of a remote read go."""

    step: int
    phase: LanePhase
    label: str
    description: str
    active_regions: list[str]
    chassis: str
    riser: str
    sockets_fitted: int
    drives: int
    devices: list[Device]
    loads: list[SocketLoad]
    lanes_supply: int            # 0 until processors are fitted
    lanes_demand: int
    lanes_spare: int
    buildable: bool
    # Devices on a processor that is not fitted: dark in a one-socket
    # what-if (Dell's pages read do not say whether one socket is sold).
    dark_devices: list[str]
    nics: int
    # The read workload, GB/s; 0 until it runs.
    drive_ceiling_gbps: float
    network_ceiling_gbps: float
    served_gbps: float
    cross_socket_gbps: float
    cross_socket_percent: float
    drive_to_network_ratio: float
    placement: Placement | None = None   # None until a read runs
    # Drives that take no part in the read under this placement.
    idle_drives: list[str] = Field(default_factory=list)
    cycle_cost: int = 1


class LaneResponse(CamelModel):
    trace: list[LaneState]
    viz: Viz | None = None
    intro_title: str = ""
    intro: str = ""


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
