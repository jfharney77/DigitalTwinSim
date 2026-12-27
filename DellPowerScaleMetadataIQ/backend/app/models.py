"""Data models for the Dell PowerScale MetadataIQ digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, docsInIndexK, indexAgeMinutes,
directoriesWalkedByQuery, regionIds, ...), so the React frontend can consume
responses directly. Field names were chosen to camelize unambiguously (see
CLAUDE.md's alias gotcha): counts in thousands end in ``_k`` and there are no
digits or acronyms in the middle of a name.

The subject is software in two places. On each PowerScale cluster, OneFS
takes a snapshot of one configured path, computes the difference against the
previous snapshot with the ChangelistCreate job, and a transfer agent sends
those entries in batches to an Elasticsearch index that lives off the
cluster. A question about files is then answered from that index. The trace
follows the index being built and kept current, then one question asked of
it. ``directories_walked_by_query`` is the field the twin exists for, and it
exists to be 0; ``index_age_minutes`` is the honest cost, and it is never 0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "namespace",   # the configured path under /ifs on one cluster
    "snapshot",    # the MetadataIQ snapshot pair on that cluster
    "changelist",  # the ChangelistCreate job and the changelist it writes
    "transfer",    # producer and consumer services plus the transfer agent
    "boundary",    # the network between the clusters and the index host
    "index",       # the Elasticsearch index, off the cluster
    "dashboard",   # Kibana, the query and visualization front end
    "client",      # whoever asks the question
    "ghost",       # the tree walk a question would otherwise need: never made
]

# Phases, in order: an index built, kept current, and asked one question.
IndexPhase = Literal[
    "unindexed",  # three clusters and no index; a question means a tree walk
    "configure",  # the index host is stood up and each cluster pointed at it
    "snapshot",   # the first cycle starts: one snapshot per cluster
    "baseline",   # the first changelist lists everything, and all of it crosses
    "cycle",      # a later cycle: the delta between two snapshots crosses
    "drift",      # between cycles: the clusters change and the index does not
    "query",      # a question is asked of the index
    "answer",     # the answer, as of the last snapshot
    "steady",     # the next cycle narrows the gap again, never to zero
]

LinkKind = Literal[
    "export",  # metadata flows a -> b
    "ask",     # a question travels a -> b
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class IndexRegion(CamelModel):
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
    """One directed hop on the map. The renderer draws the path from these,
    and the engine computes what a question can reach by following the
    ``ask`` hops."""

    a: str
    b: str
    kind: LinkKind


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class IndexAnatomy(CamelModel):
    """The metadata-path map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[IndexRegion]
    links: list[PathLink] = Field(default_factory=list)
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class IndexState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: IndexPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Clusters whose metadata is in the index, of the three.
    clusters_indexed: int = Field(ge=0, le=3)
    # Files and directories under the configured paths right now, thousands.
    entries_on_clusters_k: int = Field(ge=0)
    # Documents in the index: one per entry as of the last indexed snapshot.
    docs_in_index_k: int = Field(ge=0)
    # Entries in the changelist this step produces or transfers; 0 otherwise.
    changelist_entries_k: int = Field(ge=0)
    # Batches of up to 2,048 entries sent to the index so far. Cumulative.
    batches_sent: int = Field(ge=0)
    # MetadataIQ snapshots held across the three clusters at this step.
    snapshots_held: int = Field(ge=0)
    # Changelist jobs that had to list every entry under a path. One per
    # cluster, on the first cycle, and never again in this trace.
    cluster_full_passes: int = Field(ge=0, le=3)
    # Minutes since the snapshot the index currently reflects was taken.
    # None while no index exists. Never 0: transfer takes time.
    index_age_minutes: int | None = None
    # Changes made on the clusters since that snapshot, thousands of entries.
    changes_not_in_index_k: int = Field(ge=0)
    # The hero counter: directories opened on any cluster to answer the
    # question. Computed from what the question can reach; exists to be 0.
    directories_walked_by_query: int = Field(ge=0, le=0)
    # The counterfactual: directories a tree walk would have opened.
    tree_walk_avoided_dirs_k: int = Field(ge=0)
    # Documents the question matched, thousands; and how long the index took.
    docs_matched_k: int = Field(ge=0)
    query_ms: int = Field(ge=0)
    # Illustrative minutes since the start.
    elapsed_minutes: int
    # UI dwell ticks; the long stage (the first full build) gets the most.
    cycle_cost: int = 1


class ClusterLedger(CamelModel):
    """One cluster's line in the ledger, served so the UI can show the
    arithmetic the trace is computed from."""

    id: str
    name: str
    site: str
    workload: str
    path: str
    namespace_region_id: str
    files_k: int
    dirs_k: int
    entries_k: int
    baseline_minutes: int
    baseline_batches: int
    changes_per_minute_k: int


class IndexResponse(CamelModel):
    trace: list[IndexState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    clusters: list[ClusterLedger]
    # The question the trace asks, as text.
    question: str
    # The schedule every cluster runs, in OneFS's own wording.
    schedule: str
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to OneFS; spell out
    # jargon (snapshot, changelist, LIN, shard, API key ...) on first use.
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
