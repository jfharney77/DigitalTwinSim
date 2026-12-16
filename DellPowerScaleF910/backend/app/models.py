"""Data models for the Dell PowerScale F910 twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire, so the React frontend consumes responses directly.
Two fields carry a model number and are pinned with an explicit alias
(``usedF600Tb``, ``usedF910Tb``) because the alias generator cannot be trusted
with embedded digits; ``frontend/src/types.ts`` uses the same spelling.

The idea this twin carries: **a cluster grows one node pool at a time, and
only compatible nodes join a pool.** Its parent twin, ``DellPowerScale``,
draws six identical nodes, so pools never come up there. Here the cluster
gains a different kind of node, and three things have to be visible on every
step: which nodes are in which pool (``ExpandState.node_pools``), which nodes
are in the cluster but in no pool (``unprovisioned``), and where each
directory's data sits (``placements``). The namespace is one throughout, and
``paths`` is the same list on every step.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "namespace",  # the one file system, across both pools
    "pool",       # a node pool: the group a node must be compatible with
    "node",       # a PowerScale node in the cluster
    "policy",     # the SmartPools file pool policy
    "network",    # the back-end network between nodes
    "client",     # the clients reading and writing /ifs
    "chassis",    # the F910's 2U enclosure, a PowerEdge R760 by lineage
    "bay",        # one of the 24 front NVMe bays
    "cpu",        # the two processors
    "memory",     # DRAM, and the persistent-memory journal
    "power",      # the two power supplies
    "nic",        # the front-end and back-end network cards
]

# The expansion, in order. ``stranded`` is reached only by the one-node
# counterfactual; the default trace never visits it.
ExpandPhase = Literal[
    "running",   # four F600 nodes, one node pool, nearly full
    "rack",      # F910 nodes racked and cabled, not yet in the cluster
    "join",      # they join the cluster; their class is not the F600's
    "pool",      # three like nodes meet the minimum; a second pool forms
    "policy",    # a file pool policy names the new pool for one directory
    "move",      # the SmartPools job moves that directory's data, online
    "tiered",    # one namespace over two pools
    "stranded",  # counterfactual: one node cannot form a pool
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI.
    This twin ships no photographs (none are licensed); the field stays so
    the shared page components keep one shape."""

    url: str
    caption: str
    credit: str


class ClusterRegion(CamelModel):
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


class TwinLink(CamelModel):
    """A sibling twin this map points at (resolved to a URL in the frontend)."""

    directory: str
    port: int
    hash: str = ""
    label: str
    why: str


class ClusterAnatomy(CamelModel):
    """The map: the cluster's two pools above, one F910 opened below.
    ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ClusterRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    related: list[TwinLink] = Field(default_factory=list)


class PoolState(CamelModel):
    """One node pool on one step. ``provisioned`` is false for a group of
    like nodes that has not reached the three-node minimum: it holds no data
    and its capacity is not counted."""

    id: str
    model: str
    compatibility_class: str
    node_ids: list[str]
    provisioned: bool
    drives_per_node: int
    drive_tb: float
    raw_tb: float
    usable_tb: float
    used_tb: int
    # Share of this pool's usable space in use; 0 while unprovisioned.
    used_percent: float
    # One +2d:1n stripe across the pool, two units per node; 0 and 0 while
    # unprovisioned. The twin's derivation, as ``usable_fraction``.
    stripe_data_units: int = 0
    stripe_parity_units: int = 0
    # Usable TB one more like node would add (upper bound); null while
    # unprovisioned, and past the widest stripe the twin draws.
    next_node_usable_tb: float | None = None


class NodeCountRow(CamelModel):
    """One pool size of F910 nodes, for comparing what each usable TB costs."""

    nodes: int
    raw_tb: float
    usable_tb: float
    raw_per_usable: float


class Placement(CamelModel):
    """How much of one directory's data sits in one pool."""

    path: str
    pool_id: str
    tb: int


class PolicyMove(CamelModel):
    """A file pool policy's selection and how far the job has moved it."""

    policy: str
    path: str
    source_pool: str
    target_pool: str
    selected_tb: int
    moved_tb: int


class ExpandState(CamelModel):
    """One step of the expansion; pure data the renderer consumes."""

    step: int
    phase: ExpandPhase
    label: str
    description: str
    active_regions: list[str]
    # Illustrative wall-clock seconds since the trace began.
    elapsed_seconds: int
    # UI dwell ticks; the long stage is the policy move.
    cycle_cost: int = 1
    # Nodes that are members of the cluster, pooled or not.
    cluster_nodes: int = Field(ge=0)
    # Nodes in a provisioned pool, and nodes in the cluster but in no pool.
    provisioned_nodes: int = Field(ge=0)
    unprovisioned_nodes: int = Field(ge=0)
    unprovisioned: list[str] = Field(default_factory=list)
    # Provisioned node pools.
    pools: int = Field(ge=0)
    # Exists to be 1.
    namespaces: int = Field(ge=0)
    # Exists to be 0: directories whose path changed since the first step.
    paths_changed: int = Field(ge=0)
    # Capacity of provisioned pools only.
    raw_tb: float = Field(ge=0)
    usable_tb: float = Field(ge=0)
    # File data stored, in whole TB, cluster-wide and per pool.
    used_tb: int = Field(ge=0)
    used_f600_tb: int = Field(ge=0, alias="usedF600Tb")
    used_f910_tb: int = Field(ge=0, alias="usedF910Tb")
    used_percent: float = Field(ge=0, le=100)
    # True while the SmartPools job is relocating data.
    moving: bool = False
    node_pools: list[PoolState]
    paths: list[str]
    placements: list[Placement]
    moves: list[PolicyMove] = Field(default_factory=list)


class ScenarioInfo(CamelModel):
    """One trace this twin can play."""

    id: str
    title: str
    summary: str
    is_default: bool = False


class ExpandResponse(CamelModel):
    scenario: ScenarioInfo
    trace: list[ExpandState]
    # Drawing declarations (twinkit.viz): which trace fields the shared chart
    # components draw. Additive; the trace is unchanged.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category slots into (ids from anatomy.py).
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
    # Raw and usable by pool size, with what the figures leave out; empty on
    # a use case that does not compare pool sizes.
    node_table: list[NodeCountRow] = Field(default_factory=list)
    node_table_note: str = ""
