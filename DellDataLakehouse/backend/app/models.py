"""Data models for the Dell Data Lakehouse digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, rowsInScopeM, rowsLeftAtSourceM,
copiedToWarehouseGb, regionIds, ...), so the React frontend can consume
responses directly. Field names were chosen to camelize unambiguously (see
CLAUDE.md's alias gotcha): row counts end in ``_m`` (millions) and byte
counts in ``_gb``, with no digits or acronyms in the middle.

The subject is software on servers: the Dell Data Analytics Engine, powered
by Starburst (a distribution of the open-source Trino SQL engine), running
as one coordinator and a set of workers on PowerEdge servers, with Dell
object storage beneath the lakehouse tables. The story is one federated
query. The data stays in three systems; the query goes to each of them, and
the trace keeps a ledger of how many rows stayed where they were and how
many crossed the network to the engine. ``copied_to_warehouse_gb`` is the
field the twin exists for, and it exists to be 0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel
from twinkit.viz import Viz

RegionKind = Literal[
    "client",       # the SQL client or BI tool that asks the question
    "coordinator",  # parses, plans and schedules; scans nothing itself
    "catalog",      # metastore and table metadata: where the tables are
    "worker",       # one engine worker; scans splits and runs the join
    "ghost",        # the warehouse copy an ETL-first design loads — never built
    "network",      # the boundary rows cross between the sources and the engine
    "lake",         # an Apache Iceberg table: Parquet files plus metadata
    "objectstore",  # Dell object storage (ECS / ObjectScale) under the table
    "database",     # an external operational database reached over JDBC
    "files",        # raw text files in a data lake: no statistics, no pushdown
]

# Phases, in order: the life of one federated query.
QueryPhase = Literal[
    "idle",      # data at rest in three systems; nothing has been copied
    "parse",     # SQL arrives; the coordinator parses and resolves the names
    "plan",      # the optimizer builds a distributed plan and counts splits
    "pushdown",  # each source is handed as much of the WHERE clause as it takes
    "scan",      # workers read each source in parallel — three steps
    "join",      # the join and the leftover filter run at the engine
    "result",    # the aggregate returns to the client
    "done",      # ledger closed; the sources are exactly as they were
]


class Photo(CamelModel):
    """An image of the part; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class LakehouseRegion(CamelModel):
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


class LakehouseAnatomy(CamelModel):
    """The query-path map, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[LakehouseRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class QueryState(CamelModel):
    """One step of the trace; pure data the renderer consumes."""

    step: int
    phase: QueryPhase
    label: str
    description: str
    # Region ids on the map lit up at this step.
    active_regions: list[str]
    # Rows in the three tables the query names, in millions. 0 until the
    # plan exists, then fixed: the query's scope does not change mid-flight.
    rows_in_scope_m: int = Field(ge=0)
    # Rows that never crossed the network: pruned by table metadata or
    # filtered by the source database itself. Cumulative.
    rows_left_at_source_m: int = Field(ge=0)
    # Rows that crossed the network to the engine's workers. Cumulative.
    rows_moved_to_engine_m: int = Field(ge=0)
    # Bytes that crossed with them, in GB. Cumulative.
    moved_to_engine_gb: float = Field(ge=0)
    # Of the rows that moved, how many the engine then threw away: the
    # filter a source could not run, and rows the join did not match.
    rows_discarded_at_engine_m: int = Field(ge=0)
    # Rows that made it through the join.
    rows_joined_m: int = Field(ge=0)
    # Rows in the answer handed back to the client.
    result_rows: int = Field(ge=0)
    # Sources that accepted the query's predicate, of the three it touches.
    sources_with_pushdown: int = Field(ge=0, le=3)
    # Units of scan work (Trino calls them splits) planned and finished.
    splits_planned: int = Field(ge=0)
    splits_done: int = Field(ge=0)
    # Workers reading a source at this step: 0, or all four.
    workers_scanning: int = Field(ge=0, le=4)
    # The hero counter: data copied into a warehouse before the question
    # could be asked. It exists to be 0 on every step.
    copied_to_warehouse_gb: int = Field(ge=0, le=0)
    # The counterfactual: what an extract-and-load design would have copied
    # first to answer the same question (every byte of the three tables).
    warehouse_copy_avoided_gb: int = Field(ge=0)
    # Illustrative milliseconds since the query was submitted.
    elapsed_ms: int
    # UI dwell ticks; the long stage (the scan with no pushdown) gets the most.
    cycle_cost: int = 1


class SourceLedger(CamelModel):
    """One source's line in the ledger, served so the UI can show the
    arithmetic the trace is computed from."""

    id: str
    name: str
    system: str
    region_id: str
    rows_m: int
    at_rest_gb: int
    # What the source could do with the query's predicate.
    pushdown: bool
    mechanism: str
    rows_left_m: int
    rows_moved_m: int
    moved_gb: float
    rows_kept_by_engine_m: int


class QueryResponse(CamelModel):
    trace: list[QueryState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    ledger: list[SourceLedger]
    # The query the trace follows, as text.
    sql: str
    # The trace page's landing prose, leveled like every other block of text
    # in the app (authored in ``anatomy.py``).
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str  # one sentence
    # A paragraph for a technically skilled reader new to lakehouses; spell
    # out jargon (federation, pushdown, Iceberg, split, connector ...) on
    # first use.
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
