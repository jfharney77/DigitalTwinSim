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

from twinkit.models import CamelModel, camel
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


# --- the heal line (DCI-319): served by /api/heal, never on the trace ---------


class HealTableRow(CamelModel):
    """One pool size: how full it may be and still re-protect a lost node."""

    nodes: int
    # Share of usable space the pool may hold and still heal, (N-2)/(N-1).
    heal_share_percent: float
    # The same row if the stripe stops widening at 16+2 (the twin's
    # ``MAX_WIDENING_NODES`` assumption); differs only past nine nodes.
    capped_share_percent: float
    # Nodes left after the loss, and whether that is under Dell's pool minimum.
    survivors: int
    survivors_below_pool_minimum: bool


class PoolHeal(CamelModel):
    """One node pool on one step, asked: can it lose a node and heal?"""

    pool_id: str
    model: str
    nodes: int
    provisioned: bool
    raw_tb: float
    usable_tb: float
    used_tb: int
    # Raw space on the survivors, and the usable space they give at the
    # twin's bound: the heal line. 0 while unprovisioned.
    raw_after_tb: float
    heal_line_tb: float
    heal_line_percent: float
    # heal line minus file data; negative means the pool cannot re-protect.
    heal_margin_tb: float
    # None while the pool is not provisioned (it holds no data to heal).
    can_heal: bool | None
    survivors: int
    survivors_below_pool_minimum: bool
    # Dell's default Virtual Hot Spare reserve, one virtual drive, in raw TB,
    # and the file data past which it denies new writes (twin's arithmetic).
    vhs_reserve_tb: float
    writes_denied_above_tb: float
    # Dell's "15 to 20% free" for clusters of three to seven nodes, as TB of
    # file data on this pool; null outside that range or while unprovisioned.
    dell_free_band_low_tb: float | None = None
    dell_free_band_high_tb: float | None = None


class HealStep(CamelModel):
    step: int
    phase: ExpandPhase
    pools: list[PoolHeal]
    # The provisioned pool with the least margin, and that margin.
    worst_pool_id: str
    worst_margin_tb: float
    all_can_heal: bool
    reading: str


class HealSource(CamelModel):
    """A sentence from a Dell page and what the twin takes from it."""

    label: str
    url: str
    quote: str
    settles: str


class HealResponse(CamelModel):
    scenario_id: str
    title: str
    protection: str
    explanation: str
    # Every figure not quoted from Dell is the twin's derivation.
    derivation: str
    table: list[HealTableRow]
    steps: list[HealStep]
    sources: list[HealSource]


# --- the move planner (DCI-243): served by /api/move-plan ---------------------

Provenance = Literal["sourced", "twin's", "assumption"]


class MoveConstant(CamelModel):
    id: str
    label: str
    value: float
    unit: str
    provenance: Provenance
    note: str


class MoveLevel(CamelModel):
    """A Job Engine impact policy as a share of the bottleneck."""

    id: str
    phi: float
    rate_gbps: float
    tb_per_hour: float
    hours_for_move: float
    provenance: Provenance
    note: str


class LoadBand(CamelModel):
    """One client-load band of the assumed day, and what fits beside it."""

    id: str
    label: str
    hours: str
    client_load: float
    phi_max: float
    best_level: str
    p99_ms: float = camel("p99Ms")
    # 99th percentile with HIGH running, for the comparison the panel draws.
    p99_high_ms: float | None = camel("p99HighMs", default=None)


class MoveHour(CamelModel):
    # Hours since the plan's start, and the clock hour 0-23.
    index: int
    hour: int
    client_load: float
    level: str
    phi: float
    tb_this_hour: float
    tb_so_far: float
    # Clients' 99th-percentile read latency while the job runs in this hour.
    p99_ms: float | None = camel("p99Ms", default=None)
    over_target: bool = False
    # Why nothing moved: "", "clients", "rebuild", "window" or "done".
    idle_reason: str = ""


class MovePlan(CamelModel):
    id: str
    title: str
    rule: str
    hours: list[MoveHour]
    finished: bool
    total_h: float | None
    finishes_at: str | None
    # Calendar days after the start day on which it finishes.
    finish_day: int | None
    nights: int | None
    breaks_target: bool
    # True if some hour ran clients plus job at or past the whole bottleneck:
    # the queue has no steady state and the worst p99 is not a number.
    saturated: bool = False
    worst_p99_ms: float | None = camel("worstP99Ms", default=None)
    paused_hours: int
    moved_tb: float


class TailBracket(CamelModel):
    """The same question with a burstier read: an M/G/1 queue whose service
    time is a two-phase hyperexponential of squared coefficient of variation
    ``cv2`` (1 is the M/M/1 the planner uses). Exact for that distribution."""

    cv2: float = camel("cv2")
    # 99th percentile with nothing else on the server, ms.
    idle_p99_ms: float = camel("idleP99Ms")
    # False when the idle server already misses the target.
    attainable: bool
    load_limit: float
    night_phi_max: float
    night_level: str
    nights_for_move: int | None


class MovePlanResponse(CamelModel):
    start_hour: int
    target_p99_ms: float = camel("targetP99Ms")
    move_tb: int
    r_max_gbps: float
    bound_by: str
    write_amplification: float
    constants: list[MoveConstant]
    levels: list[MoveLevel]
    profile: list[float]
    bands: list[LoadBand]
    plans: list[MovePlan]
    brackets: list[TailBracket]
    reading: str
    caveat: str
    sources: list[HealSource]
