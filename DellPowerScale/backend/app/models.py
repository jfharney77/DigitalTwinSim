"""Data models for the Dell PowerScale scale-out NAS twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, capacityTb, usedPercent,
migrationsRequired, regionIds, ...), so the React frontend consumes
responses directly. None of the fields here camelize ambiguously (no
embedded numbers/acronyms), so no explicit aliases are needed — if you add
one that does, pin it with ``Field(alias=...)`` and check
frontend/src/types.ts by hand (see CLAUDE.md).

The twist versus every other storage twin here: **there are no volumes.**

Conventional network-attached storage makes an administrator carve capacity
into fixed containers before anyone knows what will be needed. Reality then
diverges from the guess, and the rest of the system's life is spent on the
consequences — this volume 95% full while that one sits empty, and moving
capacity between them meaning a migration, a maintenance window, and a
negotiation with whoever owns the data.

OneFS — the operating system every PowerScale node runs — declines to
partition. One file system spans every node in the cluster. Adding a node
makes the single namespace larger and the cluster redistributes data onto the
new hardware while clients keep reading. Two counters in ``NamespaceState``
exist to carry that argument: ``namespaces`` is 1 on every step at every
cluster size, and ``migrations_required`` is 0 forever — the administrative
cost conventional NAS pays quarterly and this architecture does not pay at
all. ``tests/test_engine.py`` asserts both.

This twin's sibling is DellPowerFlex: that one removed the *controller*
from block storage, this one removes the *volume* from file storage. Both
refusals buy the same freedom — the system's shape can change while it is
running.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_serializer, model_validator

from twinkit.models import CamelModel
from twinkit.viz import Viz


class _OmitsAbsent(CamelModel):
    """Leaves every field that defaults to None off the wire while it is None.

    A serializer does it, not ``Field(exclude_if=...)``: the pydantic that
    ships with Pyodide has no ``exclude_if``, so the hosted page served these
    fields as null (found 2026-12-19; PhysicsDisplay's fix, the same code).
    Only the three models that used ``exclude_if`` inherit it; on them every
    field that defaults to None is one of those.
    """

    @model_serializer(mode="wrap")
    def _omit_absent(self, handler):
        data = handler(self)
        for name, field in type(self).model_fields.items():
            if field.default is None and getattr(self, name) is None:
                data.pop(name, None)
                data.pop(field.alias, None)
        return data

RegionKind = Literal[
    "node",          # a PowerScale node: compute + memory + network + drives
    "media",         # the drives inside one node
    "protocol",      # NFS / SMB / S3 / HDFS access, reachable cluster-wide
    "interconnect",  # the back-end network the nodes stripe over
    "namespace",     # the single file system — the one shape spanning all nodes
    "management",    # cluster management and telemetry
]

# The life of a cluster, in order — including the part conventional NAS
# cannot do this way, which is growing without a migration.
NamespacePhase = Literal[
    "off",        # nodes racked, drives unjoined
    "form",       # nodes discover each other; OneFS forms one cluster
    "stripe",     # the single file system is laid out across every node
    "serve",      # NFS, SMB, S3, and HDFS all up, on every node
    "fill",       # data pours in; the one namespace fills
    "addnode",    # two nodes join; the namespace simply becomes larger
    "rebalance",  # data redistributes onto the new hardware, live
    "served",     # steady state at six nodes — same single namespace
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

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


class ClusterAnatomy(CamelModel):
    """The cluster map. ``width``/``height`` set the viewBox.

    The one region worth staring at is the namespace: it is drawn as a
    single continuous shape spanning every node, and ``tests/test_anatomy.py``
    pins it as the *only* region whose horizontal extent does. Everything
    else in the picture belongs to a node or sits in a band; the namespace
    is the one thing that refuses to be partitioned, and the drawing has to
    say so.
    """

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


class NamespaceState(_OmitsAbsent):
    """One step in the life of a cluster; pure data the renderer consumes.

    ``namespaces`` is the field this twin exists for. On a conventional NAS
    it would be a climbing count of provisioned volumes, each a future
    migration. Here it is 1, at four nodes and at six, forever. Its partner
    is ``migrations_required``, which is the bill conventional storage pays
    for having guessed wrong — and which stays at zero across the expansion,
    because there is no container boundary for data to be moved across.
    """

    step: int
    phase: NamespacePhase
    label: str
    description: str
    # Region ids in the cluster map lit up at this step.
    active_regions: list[str]
    # Illustrative wall-clock seconds since power was applied.
    elapsed_seconds: int
    # UI dwell ticks; the long stage is rebalancing onto new nodes — slow,
    # and the price of never having to migrate.
    cycle_cost: int = 1
    # Nodes participating in the cluster: 4, then 6 after expansion.
    nodes: int = Field(ge=0)
    # Exists to be 1. At every cluster size. This twin's droppedPackets.
    namespaces: int = Field(ge=0)
    # Raw capacity of the single file system. Grows only when nodes join —
    # never because anyone planned, carved, or provisioned anything.
    capacity_tb: int = Field(ge=0)
    # How full the one namespace is. Rises toward the expansion, falls
    # after it — as a consequence of new hardware, not of anything being
    # deleted or moved by hand.
    used_percent: int = Field(ge=0, le=100)
    # Also exists to be zero. The administrative cost of growth.
    migrations_required: int = Field(ge=0)
    # True while AutoBalance redistributes data onto new nodes — with
    # clients still being served, which the tests insist on.
    rebalancing: bool = False
    # Terabytes held by each node in the cluster, keyed by the node's region
    # id. Sums to capacity_tb * used_percent / 100. Empty before the cluster
    # forms; a node that has not joined yet has no key. Derived in the
    # engine from the cluster figures above (DCI-007).
    node_used_tb: dict[str, float] = Field(default_factory=dict)
    # Raw capacity of each node, same keys. Sums to capacity_tb. The gauges
    # divide by this, so no per-node size lives in the frontend.
    node_capacity_tb: dict[str, float] = Field(default_factory=dict)
    # What protection costs (DCI-394). All seven are left off the wire when
    # unset, and the default trace never sets them, so it reads exactly as it
    # did before they existed. The ``reprotect`` scenario sets them from
    # ``overhead.ledger``: the level, the pool's layout at this node count,
    # raw x that layout's usable share, the file data held, the raw space it
    # takes as laid out (unrounded; ``used_percent`` is this, rounded), and
    # whether every file sits at the pool's layout.
    protection: str | None = None
    layout_data: int | None = None
    layout_fec: int | None = None
    usable_tb: float | None = None
    file_tb: float | None = None
    on_disk_tb: float | None = None
    reprotected: bool | None = None


class NamespaceResponse(CamelModel):
    trace: list[NamespaceState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to scale-out NAS;
    # spell out jargon (OneFS, NFS/SMB/S3/HDFS, erasure coding, node pool)
    # on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str  # e.g. "3 to 252 nodes in one cluster"
    # Cluster regions this category slots into (ids from anatomy.py).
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


# --- Protection explorer (DCI-008) --------------------------------------------


PolicyId = Literal[
    "+1n", "+2d:1n", "+2n", "+3d:1n", "+3d:1n1d", "+3n", "+4d:1n", "+4d:2n", "+4n"]


class SizeClass(CamelModel):
    """One class of a file mix: a file size and its share of the logical bytes."""

    file_kib: int = Field(ge=1, le=1_048_576)
    share_pct: float = Field(ge=0.0, le=100.0)


class ProtectionQuery(_OmitsAbsent):
    """One node pool to price: the explorer's inputs. The defaults are the
    trace's final state: six nodes, 600 TB raw, 57% used."""

    nodes: int = Field(6, ge=3, le=40)
    drives_per_node: int = Field(20, ge=1, le=60)
    drive_tb: float = Field(5.0, ge=0.5, le=32.0)
    fill_pct: float = Field(57.0, ge=5.0, le=100.0)
    # The two estimates the answer leans on hardest, so a reader can move
    # them (protection.CONSTANTS carries their defaults and why).
    node_afr_pct: float = Field(2.0, ge=0.0, le=20.0)
    reprotect_mbps_per_drive: float = Field(5.0, ge=0.5, le=100.0)
    # The file-size view (TI-134). All three are left off the wire when unset,
    # so a query without them answers exactly as it did before they existed.
    file_kib: int | None = Field(None, ge=1, le=1_048_576)
    policy: PolicyId | None = None
    mix: list[SizeClass] | None = Field(None, min_length=2, max_length=3)

    @model_validator(mode="after")
    def _file_view(self) -> "ProtectionQuery":
        if self.file_kib is None and (self.policy is not None or self.mix is not None):
            raise ValueError("policy and mix need fileKib")
        if self.mix is not None and abs(sum(c.share_pct for c in self.mix) - 100.0) > 0.01:
            raise ValueError("the mix's shares must add to 100")
        return self


class ProtectionConstant(CamelModel):
    id: str
    value: float
    unit: str
    source: str
    estimated: bool


class ProtectionRow(CamelModel):
    """One protection policy on the pool, or the RAID comparison row.

    Every figure is the twin's illustration from ``twinkit.durability``, not
    a Dell durability figure. ``mttdl_years`` treats the drive datasheet's
    unreadable-sector ceiling as the real rate (pessimistic);
    ``mttdl_years_no_ure`` ignores unreadable sectors (optimistic)."""

    id: str
    label: str
    tolerates: str
    default: bool = False
    supported: bool
    why_not: str | None = None
    units_per_node: int | None = None
    parity_units: int
    data_units: int
    efficiency_pct: float
    mttdl_years: float | None = None
    mttdl_years_no_ure: float | None = None
    mttdl_years_correlated: float | None = None
    p_loss_one_year: float | None = None
    p_loss_five_years: float | None = None
    p_loss_five_years_no_ure: float | None = None
    dominant: Literal["ure", "node", "drive", "failure"] | None = None
    dominant_text: str | None = None


class FileTile(CamelModel):
    """One 128 KiB stripe unit, or one mirror copy, of the drawn file."""

    node: int
    stripe: int
    kind: Literal["copy", "data", "parity"]
    blocks: int


class SizePoint(CamelModel):
    file_kib: int
    efficiency_pct: float
    mirrored: bool


class PolicyAtSize(CamelModel):
    id: str
    copies: int
    disk_kib: int | None = None
    efficiency_pct: float | None = None


class MixRow(CamelModel):
    file_kib: int
    share_pct: float
    efficiency_pct: float


class MixResult(CamelModel):
    """A blend of size classes on the pool: logical TB the raw space holds."""

    classes: list[MixRow]
    efficiency_pct: float
    usable_tb: float
    large_file_efficiency_pct: float
    large_file_usable_tb: float


class FileAtSize(CamelModel):
    """One file of one size on the pool, without small-file packing (TI-134).

    ``why_not`` is set, and the footprint fields are empty, when the policy
    cannot be built on this pool."""

    file_kib: int
    policy: str
    why_not: str | None = None
    mirrored: bool
    copies: int
    efficiency_at_size_pct: float | None = None
    disk_kib: int | None = None
    data_blocks: int
    stripes: int = 0
    stripes_drawn: int = 0
    tiles: list[FileTile] = Field(default_factory=list)
    curve: list[SizePoint] = Field(default_factory=list)
    by_policy: list[PolicyAtSize] = Field(default_factory=list)
    mix: MixResult | None = None
    summary: str
    note: str
    packing_note: str


class ProtectionResponse(_OmitsAbsent):
    scenario: ProtectionQuery
    intro: str
    raw_tb: float
    data_tb: float
    drive_repair_hours: float
    node_repair_hours: float
    raid_repair_hours: float
    rows: list[ProtectionRow]
    comparison: ProtectionRow
    constants: list[ProtectionConstant]
    caveat: str
    at_size: FileAtSize | None = None


# --- Mirroring, neighborhoods and outages that end (DCI-008, 2026-12-26) -----

NodeStyle = Literal["stand-alone", "chassis"]


class DurabilityQuery(CamelModel):
    """One node pool for ``/api/durability``. The pool fields and their
    defaults are the protection explorer's; the last three are this view's."""

    nodes: int = Field(6, ge=3, le=40)
    drives_per_node: int = Field(20, ge=1, le=60)
    drive_tb: float = Field(5.0, ge=0.5, le=32.0)
    fill_pct: float = Field(57.0, ge=5.0, le=100.0)
    node_afr_pct: float = Field(2.0, ge=0.0, le=20.0)
    reprotect_mbps_per_drive: float = Field(5.0, ge=0.5, le=100.0)
    # The twin draws F600 nodes, which are stand-alone.
    node_style: NodeStyle = "stand-alone"
    permanent_share_pct: float = Field(10.0, ge=1.0, le=100.0)
    return_hours: float = Field(24.0, ge=0.5, le=720.0)

    @model_validator(mode="after")
    def _chassis_pool(self) -> "DurabilityQuery":
        if self.node_style == "chassis" and self.nodes < 4:
            raise ValueError("a chassis pool needs at least 4 nodes")
        return self


class NeighborhoodRow(CamelModel):
    """One policy on the pool split into neighborhoods, beside one group."""

    id: str
    supported: bool
    why_not: str | None = None
    data_units: int | None = None
    mttdl_years: float | None = None
    mttdl_years_no_ure: float | None = None
    p_loss_five_years: float | None = None
    one_group_mttdl_years: float | None = None
    one_group_mttdl_years_no_ure: float | None = None


class NeighborhoodView(CamelModel):
    node_style: NodeStyle
    sizes: list[int]
    split: bool
    ideal_size: int
    maximum_size: int
    # How many of one chassis's four nodes share a neighborhood; None for
    # stand-alone nodes.
    chassis_nodes_together: int | None = None
    note: str
    rows: list[NeighborhoodRow]


class TransientRow(CamelModel):
    """One policy with node outages split into permanent and ones that end,
    beside the permanent-only answer (the protection explorer's)."""

    id: str
    supported: bool
    why_not: str | None = None
    mttdl_years: float | None = None
    mttdl_years_no_ure: float | None = None
    p_loss_five_years: float | None = None
    p_loss_five_years_no_ure: float | None = None
    permanent_mttdl_years: float | None = None
    permanent_mttdl_years_no_ure: float | None = None
    # Expected hours a year in which some stripe cannot be read because nodes
    # are out, before any loss.
    unavailable_hours_per_year: float | None = None
    dominant: Literal["ure", "node", "drive"] | None = None
    dominant_text: str | None = None


class TransientView(CamelModel):
    permanent_share_pct: float
    return_hours: float
    note: str
    rows: list[TransientRow]


class DurabilityResponse(CamelModel):
    scenario: DurabilityQuery
    intro: str
    default_policy: str
    mirror_note: str
    mirrors: list[ProtectionRow]
    neighborhoods: NeighborhoodView
    transient: TransientView
    constants: list[ProtectionConstant]
    caveat: str


# --- What protection costs (DCI-394) ------------------------------------------


class Scenario(CamelModel):
    """One selectable trace. ``expand`` is the default trace."""

    id: str
    title: str
    kind: Literal["happy", "what-if"]
    summary: str
    hero: str
    sources: list[SourceLink] = Field(default_factory=list)


class OverheadTableRow(CamelModel):
    """One published row of Dell's +2d:1n column. ``dell_overhead`` is
    Dell's own rounding; the shares are data / (data + fec)."""

    nodes: int
    data_units: int
    fec_units: int
    dell_overhead: str
    usable_share_pct: float


class OverheadLedgerRow(CamelModel):
    """One trace step priced: raw, usable, file data and protection."""

    step: int
    nodes: int
    raw_tb: float
    layout_data: int | None = None
    layout_fec: int | None = None
    usable_tb: float
    file_tb: float
    on_disk_tb: float
    used_percent: float
    protection_tb: float
    stale_file_tb: float
    holds_as_laid_out_tb: float
    reprotected: bool


class OverheadExpansion(CamelModel):
    """The four-to-six expansion priced both ways. Terabytes are the twin's
    arithmetic; the hours are estimates on ``assumed_gb_per_s``."""

    old_nodes: int
    new_nodes: int
    old_layout: str
    new_layout: str
    raw_before_tb: float
    raw_after_tb: float
    usable_before_tb: float
    usable_after_tb: float
    usable_if_layout_stayed_tb: float
    file_tb: float
    kept_on_disk_tb: float
    kept_percent: float
    reprotected_on_disk_tb: float
    reprotected_percent: float
    freed_tb: float
    moved_tb: float
    rewritten_tb: float
    write_ratio: float
    moved_hours: float
    rewritten_hours: float
    assumed_gb_per_s: float


class OverheadResponse(CamelModel):
    protection: str
    intro: str
    guide_note: str
    restripe_note: str
    hours_note: str
    table: list[OverheadTableRow]
    # Keyed by scenario id: the same eight steps priced under each outcome.
    ledgers: dict[str, list[OverheadLedgerRow]]
    expansion: OverheadExpansion
    sources: list[SourceLink]
