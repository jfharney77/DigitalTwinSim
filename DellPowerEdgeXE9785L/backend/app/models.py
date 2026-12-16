"""Data models for the PowerEdge XE9785L digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, powerWatts, linksTrained,
switchHops, hbmGbOnline, pairGbps, ...), so the React frontend can consume
responses directly. None of the fields here camelize ambiguously (``gbps``
and ``gb`` stay lower-case after their first letter on both sides), so no
explicit aliases are needed. If you add one that does, pin it with
``Field(alias=...)`` and check frontend/src/types.ts by hand (see CLAUDE.md).

The subject is the Dell PowerEdge XE9785L: a 3 OU direct-liquid-cooled node
with two AMD EPYC hosts and eight AMD Instinct MI355X GPUs. It is the
deliberate counterpoint to the XE9680 twin. There, an NVSwitch complex fuses
eight GPUs; here there is no switch between the GPUs at all. Each MI355X has
seven AMD Infinity Fabric links, one to each of its seven peers, so the eight
form a full mesh of 28 point-to-point links. The anatomy carries those links
as data (``MeshLink``) so the frontend draws the mesh from the region data
and the tests can check it is complete.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "gpu",         # the eight MI355X OAMs on the UBB 2.0 baseboard
    "compute",     # the x86 host: two AMD EPYC 9005 and 24 DDR5 RDIMMs
    "network",     # per-GPU scale-out NICs (AMD Pensando Pollara 400)
    "storage",     # front NVMe drives and the BOSS boot module
    "coolant",     # the direct-liquid loop: supply and return to cold plates
    "airflow",     # residual fans: the parts the cold plates do not cover
    "power",       # the busbar clip fed by the rack's power shelves
    "management",  # iDRAC10, the BMC that sequences all of this
]

# Power-on phases, in order. Liquid before silicon (as in the XE9712 twin),
# the host before any GPU, then the eight GPUs wake, their Infinity Fabric
# mesh trains, and last the per-GPU NICs reach the scale-out fabric.
PowerOnPhase = Literal[
    "off",       # racked in the IR7000, blind-mated to manifold and busbar
    "coolant",   # the rack loop verifies flow through this node's cold plates
    "power",     # the busbar clip energizes; iDRAC10 wakes on standby
    "post",      # the two EPYCs boot: BIOS, DDR5 training, PCIe enumeration
    "gpuinit",   # eight MI355X come out of reset; HBM3E trains: the long stage
    "mesh",      # 28 Infinity Fabric links train: every pair one hop apart
    "fabric",    # eight 400 GbE NICs train to the leaf, one per GPU
    "ready",     # burn-in passed; the node joins the scheduler
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class NodeRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class MeshLink(CamelModel):
    """One point-to-point Infinity Fabric link between two GPU regions.

    The frontend draws a line between the two regions' centres; the tests
    check that the 28 links cover every GPU pair exactly once."""

    id: str
    a: str
    b: str


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class NodeAnatomy(CamelModel):
    """The node floorplan, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[NodeRegion]
    # The scale-up fabric, as data: the mesh the drawing derives its lines from.
    links: list[MeshLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class PowerOnState(CamelModel):
    """One step of the node power-on sequence; pure data the renderer consumes."""

    step: int
    phase: PowerOnPhase
    label: str
    description: str
    # Region ids in the node anatomy lit up at this step.
    active_regions: list[str]
    # Whole-node draw in watts; eight 1,400 W GPUs dominate it (illustrative).
    power_watts: int
    # Coolant through this node's cold plates, litres per minute (illustrative;
    # AMD recommends 2.1 L/min per OAM).
    coolant_lpm: float
    # HBM3E online across the eight GPUs, GB: 0, then 8 x 288 = 2,304.
    hbm_gb_online: int = Field(ge=0, le=2304)
    # Infinity Fabric links trained, 0 or 28: the mesh is all or nothing.
    links_trained: int = Field(ge=0, le=28)
    # Switch chips on the path between any two GPUs. Exists to be zero.
    switch_hops: int = Field(ge=0)
    # Bandwidth one GPU pair gets over its own link, GB/s bidirectional
    # (AMD: 153.6). Zero until the mesh trains.
    pair_gbps: float
    # One GPU's total scale-up bandwidth across its seven links, GB/s
    # bidirectional (7 x 153.6 = 1,075.2). Zero until the mesh trains.
    gpu_fabric_gbps: float
    # Scale-out NICs trained onto the data-center fabric, 0 then 8.
    nics_up: int = Field(ge=0, le=8)
    # Illustrative wall-clock seconds since flow was verified.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (GPU init and HBM training) gets more.
    cycle_cost: int = 1


class LinkUse(CamelModel):
    """What one traffic pattern puts on one link."""

    link_id: str
    forward: bool  # a -> b carries traffic
    backward: bool  # b -> a carries traffic


class TrafficPattern(CamelModel):
    """A way of using the mesh (``patterns.py``): which links, which way, and
    the share of one GPU's fabric it reaches."""

    id: Literal["pair", "ring", "three-rings", "seven-rings"]
    label: str
    links_used: int = Field(ge=0, le=28)  # distinct links with any traffic
    arcs_used: int = Field(ge=0, le=56)  # directed, out of 56
    # Links one GPU sends on, over its seven (the most any GPU reaches).
    gpu_egress_share: float = Field(ge=0, le=1)
    # That share of one direction of the GPU's fabric, GB/s.
    gpu_egress_gbps: float = Field(ge=0)
    uses: list[LinkUse]


class TenantJob(CamelModel):
    """One job's share of a node split between several (``patterns.tenant_split``)."""

    gpus: list[str]  # anatomy region ids
    size: int = Field(ge=1, le=8)
    links_per_gpu: int = Field(ge=0, le=7)  # size - 1
    # That many links at AMD's per-link rate, GB/s, both directions added.
    gpu_gbps: float = Field(ge=0)
    share: float = Field(ge=0, le=1)  # of this GPU's own seven links
    # The same job on the XE9680's switched board (NVIDIA H100/H200): a
    # different GPU and vendor, so compare the shares, not the GB/s.
    switched_share: float = Field(ge=0, le=1)


class TenantSplit(CamelModel):
    """The eight GPUs handed out as jobs of given sizes, and what each owns."""

    id: str  # "split-4-4"
    label: str  # "4+4"
    jobs: list[TenantJob]
    links_owned: int = Field(ge=0, le=28)
    links_idle: int = Field(ge=0, le=28)
    caption: str  # leveled


class PowerOnResponse(CamelModel):
    trace: list[PowerOnState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Names fields; carries no numbers.
    viz: Viz | None = None
    # The Power-on page's landing prose, leveled like every other block of
    # text in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""
    # Traffic patterns the map can draw on the trained mesh. Not part of the
    # trace: they are what the wiring allows, not what a step does.
    patterns: list[TrafficPattern] = Field(default_factory=list)
    # The node shared between jobs, drawn on the same mesh.
    tenant_splits: list[TenantSplit] = Field(default_factory=list)
    tenant_assumption: str = ""  # leveled: what the splits take as given
    # One switched-board GPU's fabric, GB/s both directions (XE9680, NVIDIA).
    switched_gbps: float = 0.0


class AllToAllCase(CamelModel):
    """One skew of one traffic pattern (DCI-270). Times are estimates."""

    skew: float = Field(ge=0, le=1)
    megabytes: list[list[float]]  # sender row, receiver column; diagonal stays home
    mesh_ms: float
    switch_ms: float  # a hypothetical switch of equal per-GPU bandwidth
    ratio: float  # mesh over switch


class AllToAllPattern(CamelModel):
    id: str
    label: str
    explanation: str  # leveled
    cases: list[AllToAllCase]


class AllToAllResponse(CamelModel):
    link_gbps_each_way: float
    gpu_gbps_each_way: float
    gigabytes_per_gpu: float  # illustrative scale
    patterns: list[AllToAllPattern]
    assumption: str  # leveled


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to GPU servers;
    # spell out Dell and AMD jargon (OAM, UBB, Infinity Fabric, ...) on
    # first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Node regions this category slots into (ids from anatomy.py).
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
