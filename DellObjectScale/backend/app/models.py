"""Data models for the Dell ObjectScale digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, namespaceDepth, lookupsPerKey,
listRequests, regionIds, ...), so the React frontend can consume responses
directly. Field names were chosen to camelize unambiguously (see CLAUDE.md's
alias gotcha): no digits or acronyms in the middle of a name.

The subject is object storage: a bucket is one flat table of keys, and a key
that looks like a path is a string with slashes in it. The trace follows one
object from the PUT that writes it to a GET three years later, through the
bucket growing to 120 million objects. ``namespace_depth`` is the field the
twin exists for, and it exists to be 1; ``list_requests`` is the honest cost
of having no tree to navigate.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "client",      # an application speaking S3
    "api",         # the S3-compatible endpoint, served by every node
    "router",      # request handling: hash the key, find the partition owner
    "namespace",   # the object table: one flat map from key to chunk
    "erasure",     # the chunk layer: 128 MB chunks, mirrored then erasure coded
    "datanode",    # one storage node; holds copies or fragments of chunks
    "search",      # the metadata search index, kept beside the object table
    "management",  # the management plane: nodes, rebalance, policy
    "ghost",       # the directory tree a file system would have: not here
]

# Phases, in order: the life of one object.
ObjectPhase = Literal[
    "idle",       # an empty bucket
    "put",        # the object's bytes land in an open chunk, three copies
    "shard",      # the whole key is hashed once to a partition
    "index",      # one journal entry maps key to chunk; the write is acknowledged
    "encode",     # the chunk fills, is sealed and erasure coded
    "grow",       # the bucket reaches 120 million objects; a PUT is unchanged
    "list",       # the bucket is listed, a thousand keys per request
    "search",     # the same question is put to the metadata index
    "rebalance",  # nodes are added; fragments move, keys do not
    "get",        # years later, the object is read back by the same key
    "get-wide",   # a 128 MB shard read across all 12 data fragments (DCI-138)
]

LinkKind = Literal[
    "request",  # an S3 request on its way in
    "name",     # resolving a key: handler to object table to chunk table
    "data",     # object bytes to or from chunks on the nodes
    "list",     # an enumeration of the object table
    "search",   # a query put to the metadata search index
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class ObjectRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None


class PathLink(CamelModel):
    """One directed hop on the map. The renderer draws the paths from these,
    and the engine computes what a listing and a search can reach by
    following them."""

    a: str
    b: str
    kind: LinkKind


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ObjectAnatomy(CamelModel):
    """The object-path map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ObjectRegion]
    links: list[PathLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class SampleChunk(CamelModel):
    """Where one chunk lives on this step, so the map can draw it. The chunk
    is the trace's first (chunk 0), which stands for every sealed chunk: a
    batch of eight consecutive chunks loads every node alike. Which nodes
    hold which pieces is this twin's round-robin illustration; Dell does not
    publish ObjectScale's placement rule. Node numbers are 1-based."""

    # Nodes holding a whole copy while the chunk is open; [] once sealed.
    mirror_nodes: list[int] = Field(default_factory=list)
    # Node of each of the sixteen fragments, data fragments first; [] until
    # the chunk is sealed.
    fragment_nodes: list[int] = Field(default_factory=list)
    # On the rebalance step only: the fragments that changed node (numbered
    # from 1, in order) and the node each one left.
    moved_fragments: list[int] = Field(default_factory=list)
    moved_from: list[int] = Field(default_factory=list)


class ReadOption(CamelModel):
    """One way to read (DCI-138): the plain read, an eager hedge of ``extra``
    parity reads, or a delayed one. Times in units of one fragment's mean
    service time; ``p99`` is None when the option's load is 1 or more."""

    id: str
    kind: Literal["plain", "eager", "delayed"]
    # Reads beyond the data fragments the request touches, and all issued.
    extra: int
    issued: int
    # Node utilisation once the option's extra reads are counted.
    load: float
    stable: bool
    p99: float | None = None


class ReadPlan(CamelModel):
    """Every option for one read and the one with the lowest p99."""

    width: int
    load: float
    slow: str
    choice: str
    p99: float
    plain_p99: float
    options: list[ReadOption]


class ReadStat(CamelModel):
    """The read on a GET step (DCI-138): how many data fragments it touches,
    how many it needs and issues, its p99 with and without the chosen hedge
    (units of one fragment's service time), the node load, and the slow
    node (0 for none)."""

    fragments_touched: int
    fragments_needed: int
    fragments_issued: int
    read_p99_ts: float
    read_p99_plain_ts: float
    node_load: float
    hedge_choice: str
    slow_node: int = 0


class ReadTailResponse(CamelModel):
    """``GET /api/readtail``: the panel's grid of plans for a 12-wide read."""

    t_s_ms: dict[str, float]
    t_s_estimated: bool
    quantile: float
    slow_factor: float
    slow_share: float
    trace_load: float
    slow_node: int
    plans: list[ReadPlan]
    frame: ReadPlan
    note: str


class ReclaimThreshold(CamelModel):
    value: float
    label: str
    merge_at_dead: int


class ReclaimRow(CamelModel):
    fraction: float
    pattern: str
    threshold: float
    merge_at_dead: int
    empty_share: float
    eligible_share: float
    empty_chunks: int
    merged_chunks: int
    deleted_raw_tb: float
    raw_freed_tb: float
    stuck_raw_tb: float
    raw_held_tb: float
    copied_tb: float
    copy_hours: float
    typical_dead: int


class ReclaimResponse(CamelModel):
    """``GET /api/reclaim`` (TI-130): what each modelled deletion gives back."""

    objects_per_chunk: int
    chunks: int
    raw_tb: float
    nodes: int
    mb_s_per_node: int
    rate_note: str
    default_threshold: float
    thresholds: list[ReclaimThreshold]
    rows: list[ReclaimRow]
    note: str


class ObjectState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: ObjectPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Objects in the bucket.
    objects: int = Field(ge=0)
    # The hero counter: levels in the namespace. Computed from the key table
    # the engine builds; exists to be 1 at every size.
    namespace_depth: int = Field(ge=1, le=1)
    # Directories in the namespace. Computed the same way; exists to be 0.
    directories: int = Field(ge=0, le=0)
    # Table lookups needed to resolve the key in play on this step, and what
    # a directory tree would need for the same name (one per component).
    # Both 0 on steps that resolve no key.
    lookups_per_key: int = Field(ge=0, le=1)
    tree_lookups_per_key: int = Field(ge=0)
    # The partition of the object table the key hashes to; None until hashed.
    partition: int | None = None
    # Storage nodes in the cluster.
    nodes: int = Field(ge=0)
    # Sealed 128 MB chunks, and the fragments that hold them (16 per chunk).
    chunks_sealed: int = Field(ge=0)
    fragments_stored: int = Field(ge=0)
    # Full copies of the open chunk the key's object sits in: 3 until the
    # chunk is sealed and erasure coded, then 0.
    mirror_copies: int = Field(ge=0, le=3)
    # How many copies or fragments of the object's chunk can be lost, and
    # how many whole nodes, without losing the object.
    fragment_losses_tolerated: int = Field(ge=0)
    node_losses_tolerated: int = Field(ge=0)
    # Logical data in sealed chunks and the raw space their fragments take,
    # decimal terabytes. raw x 12 == logical x 16, exactly.
    logical_tb: int = Field(ge=0)
    raw_tb: int = Field(ge=0)
    # The honest cost. Requests and keys read to answer the question by
    # listing; 0 until the listing is made.
    list_requests: int = Field(ge=0)
    keys_enumerated: int = Field(ge=0)
    list_seconds: int = Field(ge=0)
    # The same question put to the metadata search index.
    search_requests: int = Field(ge=0)
    keys_returned: int = Field(ge=0)
    search_ms: int = Field(ge=0)
    # Fragments moved by a rebalance, and keys whose name or object-table
    # entry changed because of it. The second exists to be 0.
    fragments_moved: int = Field(ge=0)
    keys_changed: int = Field(ge=0, le=0)
    # The rebalance as a job with a duration and an order (DCI-124); all
    # zero or empty until the rebalance step. ``moved_tb`` is the data the
    # moved fragments hold, decimal terabytes. ``rebalance_hours`` is the
    # time to copy it at an illustrative per-node rate (Dell publishes
    # none). ``rebalance_order`` is the order this twin moves it in, and
    # ``exposure_hours`` the mean time a chunk then stays at the lower node
    # tolerance. Computed in ``rebalance.py``; hours to one decimal.
    moved_tb: int = Field(default=0, ge=0)
    rebalance_hours: float = Field(default=0.0, ge=0)
    rebalance_order: str = ""
    exposure_hours: float = Field(default=0.0, ge=0)
    # Where the trace's first chunk sits on this step (DCI-121): derived from
    # mirror_nodes() and placement(), for the map's copy bars and pips.
    sample_chunk: SampleChunk = Field(default_factory=SampleChunk)
    # Illustrative seconds since the start.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the listing) gets the most.
    cycle_cost: int = 1
    # The read on the two GET steps (DCI-138); omitted on every other step,
    # so those steps serve the bytes they served before it existed.
    read: ReadStat | None = None

    @model_serializer(mode="wrap")
    def _drop_unset_read(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if isinstance(data, dict) and "read" in data and data["read"] is None:
            del data["read"]
        return data


class KeyRow(CamelModel):
    """One sample key, served so the UI can show that slashes change
    nothing: every key is one lookup in a flat table, whatever it looks
    like."""

    key: str
    slashes: int
    partition: int
    flat_lookups: int
    tree_lookups: int


class RebalanceOrderRow(CamelModel):
    """One order the rebalance could move fragments in, and what it costs."""

    id: str
    label: str
    # Mean share of the move a chunk spends at the lower tolerance, and the
    # same in hours at the plan's rate.
    exposure_fraction: float
    exposure_hours: float
    # Hours into the move before any chunk can be fully moved.
    first_protected_hours: float
    # Share of chunks at the higher tolerance when i/16 of the move is done.
    protected: list[float]


class RebalancePlan(CamelModel):
    """The rebalance step's duration and the three modelled orders (DCI-124).
    The rate is illustrative and the orders are this twin's model, not a
    description of Dell's Smart Rebalance."""

    moved_tb: int
    per_node_tb: int
    old_nodes: int
    new_nodes: int
    mb_s_per_node: int
    rate_estimated: bool = True
    rate_note: str
    hours: float
    # Node losses every chunk survives until its fragments land, and after.
    tolerance_during: int
    tolerance_after: int
    # The order the trace's own step reports.
    order: str
    orders: list[RebalanceOrderRow]
    note: str


class ObjectResponse(CamelModel):
    trace: list[ObjectState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
    # The rebalance step's duration and orders, drawn beside the trace on
    # that step. Additive (DCI-124).
    rebalance: RebalancePlan | None = None
    keys: list[KeyRow]
    # The key the trace follows, and the question asked of the bucket.
    key: str
    question: str
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to object storage;
    # spell out jargon (bucket, key, chunk, erasure coding ...) on first use.
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    # Map regions this category lives in (ids from anatomy.py).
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
