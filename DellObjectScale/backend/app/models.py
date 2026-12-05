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

from pydantic import Field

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
    # Illustrative seconds since the start.
    elapsed_seconds: int
    # UI dwell ticks; the long stage (the listing) gets the most.
    cycle_cost: int = 1


class KeyRow(CamelModel):
    """One sample key, served so the UI can show that slashes change
    nothing: every key is one lookup in a flat table, whatever it looks
    like."""

    key: str
    slashes: int
    partition: int
    flat_lookups: int
    tree_lookups: int


class ObjectResponse(CamelModel):
    trace: list[ObjectState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared chart components draw. Additive; the trace is unchanged.
    viz: Viz | None = None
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
