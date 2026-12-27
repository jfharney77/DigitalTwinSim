"""Pure query engine for the Dell Data Lakehouse twin.

``simulate()`` returns the deterministic trace of one federated SQL query:
parsed and planned by the coordinator, pushed down to three sources, scanned
by four workers, joined at the engine, and answered. Same purity rule as
every other twin in this repo: no FastAPI, no IO, no timers. The frontend
owns the playback clock, and each ``QueryState`` is plain data.

The one idea is a ledger, so the ledger lives here as small pure functions
the tests pin directly. For every source the query touches:

* ``rows_moved = rows * keep_num / keep_den`` is what crosses the network to
  the engine after the source (or the table's own metadata) has applied as
  much of the WHERE clause as it can. ``rows_left = rows - rows_moved``
  never leaves the system it lives in.
* A source with **no pushdown** has ``keep = 1/1``: every row moves, and the
  filter runs at the engine afterwards. That is the honest cost, and the
  trace dwells on it.
* ``moved_gb = rows_moved * moved_bytes_per_row`` (columnar sources ship only
  the columns the query names; text files ship whole rows).
* ``copied_to_warehouse_gb`` is 0 on every step. The counterfactual,
  ``warehouse_copy_avoided_gb``, is every byte of the three tables at rest:
  what an extract-and-load design copies before the first question is asked.

The table sizes, selectivities, split size and timings are illustrative.
The mechanisms (partition pruning from Iceberg metadata, predicate pushdown
into a JDBC source, a text-file table that cannot skip anything) are how the
open-source Trino engine documents them. The three scans are drawn one after
another so each can be read; a real engine runs them at the same time.
Dynamic filtering, which would let the small side of the join shrink the
large scan further, is left out of the numbers and named in the prose.
"""

from __future__ import annotations

from dataclasses import dataclass

from .leveling import L
from .models import QueryState, SourceLedger

# --- the query ---------------------------------------------------------------

SQL = """\
SELECT c.segment,
       date_trunc('week', o.order_date) AS week,
       count(*)      AS damaged_returns,
       sum(o.amount) AS order_value
FROM   lakehouse.sales.orders   AS o   -- Iceberg table on object storage
JOIN   crm.public.customers     AS c   -- PostgreSQL
       ON o.customer_id = c.id
JOIN   exports.legacy.returns   AS r   -- CSV files in a data lake
       ON r.order_id = o.order_id
WHERE  o.order_date >= DATE '2026-07-01'
  AND  o.order_date <  DATE '2026-10-01'
  AND  c.region = 'EMEA'
  AND  r.reason = 'damaged'
GROUP  BY 1, 2"""

# --- the sources -------------------------------------------------------------


@dataclass(frozen=True)
class Source:
    """One table the query names, and what its home system can do for it."""

    id: str
    name: str
    system: str
    region_id: str
    rows_m: int                 # rows at rest, millions
    bytes_per_row: int          # at rest
    pushdown: bool              # does the predicate travel to this source?
    mechanism: str
    keep_num: int               # fraction of rows that still has to move
    keep_den: int
    moved_bytes_per_row: int    # bytes per row that crosses the network
    engine_keep_num: int        # fraction of moved rows the engine's own
    engine_keep_den: int        # filter keeps (1/1 when the source filtered)
    single_split: bool          # a JDBC table is read as one split


#: 36 monthly partitions, three of them inside the query's date range.
ORDERS = Source(
    id="orders",
    name="lakehouse.sales.orders",
    system="Apache Iceberg table (Parquet) on Dell object storage",
    region_id="src-lake",
    rows_m=24_000,
    bytes_per_row=200,
    pushdown=True,
    mechanism=(
        "Partition pruning from Iceberg metadata: 3 of 36 monthly partitions "
        "are opened, and only 3 of 25 columns are read from them."
    ),
    keep_num=3,
    keep_den=36,
    moved_bytes_per_row=24,
    engine_keep_num=1,
    engine_keep_den=1,
    single_split=False,
)

CUSTOMERS = Source(
    id="customers",
    name="crm.public.customers",
    system="PostgreSQL operational database",
    region_id="src-db",
    rows_m=40,
    bytes_per_row=500,
    pushdown=True,
    mechanism=(
        "Predicate pushdown: region = 'EMEA' is sent to PostgreSQL as a "
        "WHERE clause, and the database returns one row in five."
    ),
    keep_num=1,
    keep_den=5,
    moved_bytes_per_row=40,
    engine_keep_num=1,
    engine_keep_den=1,
    single_split=True,
)

RETURNS = Source(
    id="returns",
    name="exports.legacy.returns",
    system="CSV files in a data lake (Hive-style table)",
    region_id="src-files",
    rows_m=600,
    bytes_per_row=150,
    pushdown=False,
    mechanism=(
        "None. Text files carry no statistics and the table is not "
        "partitioned by reason, so every row is read and the filter runs "
        "at the engine."
    ),
    keep_num=1,
    keep_den=1,
    moved_bytes_per_row=150,
    engine_keep_num=1,
    engine_keep_den=10,
    single_split=False,
)

#: In the order the trace scans them.
SOURCES: tuple[Source, ...] = (ORDERS, CUSTOMERS, RETURNS)

#: Illustrative: megabytes of scan work per split for file-based sources.
SPLIT_MB = 64
WORKER_COUNT = 4
#: Rows out of the three-way join, in millions (illustrative: 60 M damaged
#: returns, 1/12 of them on last-quarter orders, 1/5 of those from EMEA).
ROWS_JOINED_M = 1
#: 5 customer segments x 13 weeks in the quarter.
RESULT_ROWS = 5 * 13

WORKERS = [f"worker-w{i}" for i in range(1, WORKER_COUNT + 1)]
GHOST = "warehouse-copy"
ENGINE_SIDE = ["client", "coordinator", "catalog", *WORKERS]


# --- the arithmetic ----------------------------------------------------------


def at_rest_gb(s: Source) -> int:
    """Size of the table where it lives. Millions of rows x bytes = MB."""
    return s.rows_m * s.bytes_per_row // 1000


def rows_moved_m(s: Source) -> int:
    """Rows that cross to the engine once the source has done what it can."""
    return s.rows_m * s.keep_num // s.keep_den


def rows_left_m(s: Source) -> int:
    """Rows that never leave: pruned by metadata or filtered at the source."""
    return s.rows_m - rows_moved_m(s)


def moved_mb(s: Source) -> int:
    return rows_moved_m(s) * s.moved_bytes_per_row


def moved_gb(s: Source) -> float:
    return moved_mb(s) / 1000


def rows_kept_by_engine_m(s: Source) -> int:
    """Of the rows that moved, what survives the engine's leftover filter."""
    return rows_moved_m(s) * s.engine_keep_num // s.engine_keep_den


def rows_discarded_at_engine_m(s: Source) -> int:
    return rows_moved_m(s) - rows_kept_by_engine_m(s)


def splits_for(s: Source) -> int:
    """Units of scan work: one per ``SPLIT_MB`` read, or one for JDBC."""
    if s.single_split:
        return 1
    return -(-moved_mb(s) // SPLIT_MB)


def scope_m() -> int:
    return sum(s.rows_m for s in SOURCES)


def warehouse_copy_gb() -> int:
    """What an extract-and-load design copies before the first question."""
    return sum(at_rest_gb(s) for s in SOURCES)


def ledger() -> list[SourceLedger]:
    return [
        SourceLedger(
            id=s.id,
            name=s.name,
            system=s.system,
            region_id=s.region_id,
            rows_m=s.rows_m,
            at_rest_gb=at_rest_gb(s),
            pushdown=s.pushdown,
            mechanism=s.mechanism,
            rows_left_m=rows_left_m(s),
            rows_moved_m=rows_moved_m(s),
            moved_gb=moved_gb(s),
            rows_kept_by_engine_m=rows_kept_by_engine_m(s),
        )
        for s in SOURCES
    ]


LEDGER = ledger()


def _after(scanned: int) -> dict[str, float | int]:
    """Cumulative ledger counters once the first ``scanned`` sources are read."""
    done = SOURCES[:scanned]
    return dict(
        rows_left_at_source_m=sum(rows_left_m(s) for s in done),
        rows_moved_to_engine_m=sum(rows_moved_m(s) for s in done),
        moved_to_engine_gb=sum(moved_mb(s) for s in done) / 1000,
        splits_done=sum(splits_for(s) for s in done),
    )


# --- the trace ---------------------------------------------------------------


def simulate() -> list[QueryState]:
    """The whole query, as data."""
    scope = scope_m()
    avoided = warehouse_copy_gb()
    splits = sum(splits_for(s) for s in SOURCES)
    pushed = sum(1 for s in SOURCES if s.pushdown)
    discarded = sum(rows_discarded_at_engine_m(s) for s in SOURCES)
    nothing = _after(0)
    everything = _after(len(SOURCES))

    return [
        QueryState(
            step=0,
            phase="idle",
            label="Data at rest in three systems, nothing copied",
            description=L(
                novice=(
                    "Before anyone asks a question, a company's data sits in "
                    "different places, each built for a different job. Here "
                    "there are three. Orders, 24 billion of them, are kept as "
                    "a table of files on Dell object storage, a system that "
                    "holds very large amounts of data cheaply. Customers, 40 "
                    "million, live in a database that the sales staff use all "
                    "day. Product returns, 600 million, are plain text files "
                    "exported from an old system. The usual way to ask one "
                    "question across all three is to copy everything into a "
                    "single big database first, called a data warehouse. The "
                    "dashed box at the bottom of the map is that copy. In "
                    "this twin it is never made, and the counter for it stays "
                    "at zero from start to finish."
                ),
                plain=(
                    "Three sources, each where it already lives: an orders "
                    "table (24 billion rows, 4.8 TB) stored as Apache Iceberg "
                    "on Dell object storage, a customers table (40 million "
                    "rows) in a PostgreSQL database, and returns (600 million "
                    "rows) as CSV text files. A warehouse design would copy "
                    "all 4.91 TB into one place before any question could be "
                    "asked. That copy is the dashed box on the map. It is "
                    "never loaded here, and the copied counter reads 0 on "
                    "every step."
                ),
                standard=(
                    "The data is at rest in three systems. Orders are an "
                    "Apache Iceberg table (an open table format: Parquet data "
                    "files plus metadata that lists them) of 24 billion rows "
                    "and 4.8 TB on Dell object storage. Customers, 40 million "
                    "rows, are in a PostgreSQL operational database. Returns, "
                    "600 million rows, are CSV files in a data lake. An "
                    "extract-and-load design would copy all 4.91 TB into a "
                    "warehouse before the first question; that copy is drawn "
                    "dashed and is never made. The engine holds no data of "
                    "its own. Sizes are illustrative."
                ),
                technical=(
                    "Idle. Three catalogs: lakehouse (Iceberg/Parquet on S3 "
                    "object storage, 24,000 M rows, 4,800 GB, 36 monthly "
                    "partitions), crm (PostgreSQL over JDBC, 40 M rows, "
                    "20 GB), exports (Hive-style table over CSV, 600 M rows, "
                    "90 GB). 4,910 GB at rest. copiedToWarehouseGb = 0 and "
                    "stays 0; the engine is compute only. Illustrative sizes."
                ),
                expert=(
                    "Idle. Iceberg 4.8 TB + PostgreSQL 20 GB + CSV 90 GB at "
                    "rest. Copied: 0."
                ),
            ),
            active_regions=[],
            rows_in_scope_m=0,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=0,
            splits_planned=0,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=0,
            elapsed_ms=0,
            cycle_cost=1,
            **nothing,
        ),
        QueryState(
            step=1,
            phase="parse",
            label="The query arrives at the coordinator",
            description=L(
                novice=(
                    "An analyst types a question in SQL, the standard "
                    "language for asking databases things: how many damaged "
                    "returns did customers in Europe, the Middle East and "
                    "Africa send back last quarter, week by week? The "
                    "question goes to one server called the coordinator. The "
                    "coordinator does not hold any of the data. Its first job "
                    "is to read the question, check that it makes sense, and "
                    "look up each table name in a catalog, which is a "
                    "directory saying which system each table lives in and "
                    "how to reach it. The question names three tables, and "
                    "the catalog points to three different systems."
                ),
                plain=(
                    "The client sends one SQL statement to the coordinator, "
                    "the engine's single entry point. The coordinator parses "
                    "it and resolves the three table names against the "
                    "catalog, which says each lives in a different system: "
                    "object storage, PostgreSQL, and a folder of CSV files. "
                    "No data has been touched. To the analyst it looks like "
                    "one database with three schemas."
                ),
                standard=(
                    "The client submits one SQL statement to the coordinator. "
                    "The coordinator parses it, checks it, and resolves each "
                    "three-part table name (catalog, schema, table) to a "
                    "connector, the plug-in that knows how to talk to one "
                    "kind of source. The statement names three catalogs, so "
                    "three connectors are involved: Iceberg, PostgreSQL and "
                    "Hive. That is what federated means here: one statement, "
                    "several systems, joined as if they were one. No source "
                    "has been asked for a row yet."
                ),
                technical=(
                    "Client protocol to the coordinator; parse and analyze. "
                    "Names resolve catalog.schema.table to connectors: "
                    "iceberg, postgresql, hive. Column types and access "
                    "rights are checked from connector metadata. No splits, "
                    "no source I/O beyond metadata."
                ),
                expert=(
                    "Parse, analyze, resolve three catalogs to three "
                    "connectors. Metadata only."
                ),
            ),
            active_regions=["client", "coordinator", "catalog"],
            rows_in_scope_m=0,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=0,
            splits_planned=0,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=0,
            elapsed_ms=40,
            cycle_cost=1,
            **nothing,
        ),
        QueryState(
            step=2,
            phase="plan",
            label="A distributed plan: 24.64 billion rows in scope",
            description=L(
                novice=(
                    "Now the coordinator works out how to answer. It reads "
                    "descriptions of the three tables, not the tables "
                    "themselves: how many rows, how the files are organised, "
                    "what each system is able to do. Together the three "
                    "tables hold 24.64 billion rows, about 4.91 terabytes. "
                    "That is the scope of the question, and it is also "
                    "exactly what would have had to be copied into a "
                    "warehouse first. The coordinator then cuts the work "
                    "into 2,158 small pieces, called splits, that can be "
                    "handed out to four worker servers and done side by "
                    "side. The plan is the only thing that exists so far. "
                    "The data has not moved."
                ),
                plain=(
                    "The coordinator's optimizer builds a plan from table "
                    "metadata and statistics. The three tables total 24,640 "
                    "million rows and 4,910 GB at rest; that is the query's "
                    "scope, and the amount a warehouse would have copied in "
                    "advance. The plan is divided into stages, and the "
                    "reading is divided into 2,158 splits, the units of scan "
                    "work that workers pick up in parallel. Nothing has been "
                    "read yet except metadata."
                ),
                standard=(
                    "The optimizer turns the statement into a distributed "
                    "plan: scans at the leaves, the joins and the aggregate "
                    "above them, split into stages that run on different "
                    "workers. It uses table statistics from each connector to "
                    "order the joins. The scope is fixed here: 24,640 million "
                    "rows, 4,910 GB at rest across the three sources, which "
                    "is also what an extract-and-load design would have "
                    "copied before this point. The scans are divided into "
                    "2,158 splits (64 MB of reading each in this twin, one "
                    "for the database table). So far the coordinator has read "
                    "metadata and nothing else."
                ),
                technical=(
                    "Cost-based planning from connector statistics; plan "
                    "fragmented into stages. Scope 24,640 M rows / 4,910 GB "
                    "at rest (= warehouseCopyAvoidedGb). Split enumeration: "
                    "750 (Iceberg, after pruning) + 1 (JDBC) + 1,407 (CSV) = "
                    "2,158 at an illustrative 64 MB per split. Iceberg "
                    "manifests are read from object storage at this point; "
                    "no data files."
                ),
                expert=(
                    "CBO, fragments, 2,158 splits. Scope 24,640 M rows, "
                    "4,910 GB. Metadata I/O only."
                ),
            ),
            active_regions=["coordinator", "catalog"],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=0,
            splits_planned=splits,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=400,
            cycle_cost=2,
            **nothing,
        ),
        QueryState(
            step=3,
            phase="pushdown",
            label="Predicates pushed down: two sources accept, one cannot",
            description=L(
                novice=(
                    "This is the step the whole design depends on. The "
                    "question has conditions in it: only last quarter, only "
                    "one region, only damaged goods. Instead of fetching "
                    "everything and sorting it out afterwards, the "
                    "coordinator hands each condition to the system that "
                    "holds the matching data and asks it to do the filtering "
                    "there. Two of the three can. The orders table keeps a "
                    "list of which files hold which months, so 33 of its 36 "
                    "months need never be opened. The customer database "
                    "understands the condition directly and will send back "
                    "only customers in the region. The third source cannot "
                    "help: plain text files have no index and no summary, so "
                    "there is no way to find the damaged returns without "
                    "reading every line. All three sources on the right of "
                    "the map are lit, because each has now been told what is "
                    "wanted. No rows have moved yet."
                ),
                plain=(
                    "Pushdown: the coordinator gives each source as much of "
                    "the WHERE clause as it can use. The Iceberg table's "
                    "metadata records which files belong to which month, so "
                    "the date range prunes 33 of 36 partitions before any "
                    "file is opened. PostgreSQL receives region = 'EMEA' as "
                    "part of the SQL it is sent and filters on its own "
                    "disks. The CSV table can take nothing: text files have "
                    "no statistics and are not organised by reason, so the "
                    "filter will have to run at the engine. Two of three "
                    "sources accept."
                ),
                standard=(
                    "Predicate pushdown is the query travelling to the data. "
                    "Each connector is offered the predicates on its table "
                    "and reports which it can apply at the source. Iceberg "
                    "applies the date range to its metadata: the table is "
                    "partitioned by month, so 3 of 36 partitions survive, and "
                    "only the 3 columns the query names will be read "
                    "(projection pushdown). The PostgreSQL connector rewrites "
                    "region = 'EMEA' into the SQL it sends, so the database "
                    "filters with its own index. The Hive connector over CSV "
                    "can apply nothing: no column statistics, no partition on "
                    "reason. That predicate stays in the plan as a filter at "
                    "the engine. Two of three sources accept; the third is "
                    "where the cost will be."
                ),
                technical=(
                    "Connector pushdown negotiation. iceberg: order_date "
                    "range to partition pruning via manifest partition "
                    "summaries (3/36), projection to 3/25 columns. "
                    "postgresql: equality on region pushed into the remote "
                    "query. hive (CSV): no file statistics, no partition "
                    "match, full rows; reason = 'damaged' remains a "
                    "ScanFilter at the engine. sourcesWithPushdown = 2. "
                    "Dynamic filtering from the join's build side would cut "
                    "the Iceberg scan further and is not modelled."
                ),
                expert=(
                    "Pushdown: Iceberg 3/36 partitions, 3/25 columns; "
                    "PostgreSQL remote WHERE; CSV none. 2 of 3."
                ),
            ),
            active_regions=[
                "coordinator", "catalog", "src-lake", "src-db", "src-files",
            ],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=600,
            cycle_cost=2,
            **nothing,
        ),
        QueryState(
            step=4,
            phase="scan",
            label="Workers scan the Iceberg table: 22 billion rows never read",
            description=L(
                novice=(
                    "The four workers start reading, all at once, each taking "
                    "pieces of the job from the coordinator's list. They "
                    "start with the orders table on object storage. Because "
                    "the table's own records say which files hold which "
                    "month, the workers open only the files for the three "
                    "months in question and skip the rest without touching "
                    "them. Inside those files they read only three of the 25 "
                    "columns, because the data is stored column by column. "
                    "The result: 22 billion rows stay exactly where they are, "
                    "unread. Two billion rows are read, and because only "
                    "three columns are taken, they amount to 48 gigabytes "
                    "out of a 4,800 gigabyte table. That is one percent of "
                    "it crossing the network."
                ),
                plain=(
                    "All four workers read the Iceberg table in parallel, "
                    "fetching Parquet files straight from object storage. "
                    "Partition pruning leaves 3 of 36 months, so 22,000 "
                    "million rows are never read and 2,000 million are. "
                    "Parquet is columnar, so only the 3 columns the query "
                    "uses are fetched: 48 GB crosses the network from a "
                    "4,800 GB table, 1% of it. The coordinator hands out "
                    "splits and reads no data itself."
                ),
                standard=(
                    "The four workers scan the Iceberg table in parallel, "
                    "each pulling splits from the coordinator and reading "
                    "Parquet files directly from object storage. The "
                    "coordinator schedules and is not in the read path. "
                    "Pruning decided at planning time means 33 monthly "
                    "partitions are never opened: 22,000 million rows stay "
                    "at the source. The remaining 2,000 million are read, "
                    "but only 3 of 25 columns, so 48 GB crosses the network "
                    "out of 4,800 GB at rest. Object storage does no "
                    "computing here; the saving comes from metadata that "
                    "says what not to ask for. The three scans are drawn one "
                    "after another so each can be read; a real engine runs "
                    "them together."
                ),
                technical=(
                    "Stage 1 scan, 750 splits over 4 workers, S3 range reads "
                    "of Parquet column chunks. 22,000 M rows pruned by "
                    "partition, 2,000 M read at 24 B/row for 3 columns: "
                    "48 GB moved of 4,800 GB (1.0%). Row-group min/max "
                    "statistics could skip more within the files; not "
                    "modelled. Coordinator assigns splits only."
                ),
                expert=(
                    "Iceberg scan: 750 splits, 2,000 M rows, 48 GB of "
                    "4,800 GB. 22,000 M pruned."
                ),
            ),
            active_regions=["coordinator", *WORKERS, "network", "src-lake", "object-store"],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=WORKER_COUNT,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=9_000,
            cycle_cost=3,
            **_after(1),
        ),
        QueryState(
            step=5,
            phase="scan",
            label="PostgreSQL filters at the source: only matching rows cross",
            description=L(
                novice=(
                    "Next, the customer database. Here the filtering is done "
                    "by the database itself. The engine sends it a small "
                    "query of its own: give me the ID and segment of every "
                    "customer in the region. The database looks through its "
                    "40 million customers using its own index, on its own "
                    "disks, and sends back only the 8 million that match. "
                    "The other 32 million never leave it. What crosses the "
                    "network is 0.32 gigabytes from a 20 gigabyte table. "
                    "This is the idea of the whole product in one step: the "
                    "question went to where the data lives, and only the "
                    "rows that answer it came back."
                ),
                plain=(
                    "The PostgreSQL connector sends the database a query "
                    "with the pushed-down WHERE clause. PostgreSQL does the "
                    "filtering: of 40 million customers, 8 million match and "
                    "are returned; 32 million never leave the database. "
                    "0.32 GB crosses from a 20 GB table. The query travelled "
                    "to the data and only matching rows came back. The cost "
                    "is that the operational database did the work, on top "
                    "of its day job."
                ),
                standard=(
                    "The PostgreSQL connector issues a remote query carrying "
                    "the pushed-down predicate, and the database evaluates "
                    "it with its own index and its own CPU. Of 40 million "
                    "customers, 8 million match and cross the network, two "
                    "columns each: 0.32 GB from a 20 GB table. The other 32 "
                    "million rows are filtered at the source and never move. "
                    "This is the one idea at its plainest: only matching "
                    "rows cross. The honest footnote is that the work did "
                    "not vanish. An operational database just ran an "
                    "analytical filter, which is why heavy federation "
                    "against a busy transactional system is usually pointed "
                    "at a read replica."
                ),
                technical=(
                    "JDBC source, one split: remote SELECT id, segment FROM "
                    "customers WHERE region = 'EMEA'. 8 M of 40 M rows "
                    "returned at 40 B/row = 0.32 GB of 20 GB; 32 M filtered "
                    "at source. Cumulative: 22,032 M left, 2,008 M moved, "
                    "48.32 GB. Load lands on the source database; replicas "
                    "are the usual mitigation."
                ),
                expert=(
                    "PostgreSQL remote WHERE: 8 M of 40 M rows, 0.32 GB. "
                    "32 M filtered at source."
                ),
            ),
            active_regions=["coordinator", *WORKERS, "network", "src-db"],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=WORKER_COUNT,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=12_000,
            cycle_cost=2,
            **_after(2),
        ),
        QueryState(
            step=6,
            phase="scan",
            label="The honest cost: the CSV source ships every row",
            description=L(
                novice=(
                    "Now the source that could not help. The returns are "
                    "plain text files, one return per line. Nothing records "
                    "which lines are about damaged goods, so the only way to "
                    "find them is to read all of them. The workers pull in "
                    "every one of the 600 million rows, all 90 gigabytes. "
                    "Not a single row is left behind at the source. This is "
                    "the slowest step in the whole query, and the playback "
                    "stays on it longest for that reason. Look at the "
                    "numbers: this source is less than two percent of the "
                    "data in the question, and it is about two thirds of "
                    "everything that had to be moved. Sending the question "
                    "to the data only saves work when the data's home can "
                    "do some of the work."
                ),
                plain=(
                    "The CSV table has no pushdown, so the workers read all "
                    "of it: 600 million rows, 90 GB, every column, with "
                    "nothing left at the source. This is the longest stage "
                    "of the query. The returns table is 1.8% of the bytes at "
                    "rest and 65% of the bytes moved. Federation is only as "
                    "cheap as each source's ability to filter for itself; a "
                    "source that cannot ships everything."
                ),
                standard=(
                    "The returns table is CSV text, and it takes the longest "
                    "of anything in the trace. With no statistics and no "
                    "partition on reason, the Hive connector can skip "
                    "nothing: the workers read all 600 million rows, whole "
                    "rows, 90 GB. Rows left at the source: 0. This one "
                    "table is 1.8% of the data at rest in the query and 65% "
                    "of what crosses the network. That is the honest cost of "
                    "federation. The query still travels to the data, but a "
                    "source that cannot apply the predicate ships everything "
                    "and the engine pays for the filter. The usual fix is "
                    "not a warehouse; it is rewriting this one table as "
                    "Iceberg, partitioned on the column people filter by."
                ),
                technical=(
                    "Hive connector over CSV: 1,407 splits, full-row text "
                    "decode, no stats, no pruning. 600 M rows / 90 GB moved "
                    "of 90 GB (100%). Unique max cycleCost. Cumulative: "
                    "22,032 M left at source, 2,608 M moved, 138.32 GB "
                    "(2.8% of 4,910 GB at rest); this source is 65% of "
                    "bytes moved. Remedy: CTAS into a partitioned Iceberg "
                    "table."
                ),
                expert=(
                    "CSV, no pushdown: 600 M rows, 90 GB, all moved. 65% of "
                    "bytes moved from 1.8% of bytes at rest."
                ),
            ),
            active_regions=["coordinator", *WORKERS, "network", "src-files"],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=0,
            rows_joined_m=0,
            result_rows=0,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=WORKER_COUNT,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=55_000,
            cycle_cost=6,
            **everything,
        ),
        QueryState(
            step=7,
            phase="join",
            label="The join happens at the engine",
            description=L(
                novice=(
                    "All the rows that had to move are now in the workers' "
                    "memory, and the sources have gone quiet. Two jobs "
                    "remain, and both are done by the engine. First, the "
                    "filter the text files could not do: of the 600 million "
                    "returns that were shipped, only 60 million are for "
                    "damaged goods, so 540 million rows were moved for "
                    "nothing and are thrown away here. Second, the join, "
                    "which means matching rows from the three tables that "
                    "belong together: each return with its order, each order "
                    "with its customer. The workers pass rows among "
                    "themselves to do it. One million matched rows come out. "
                    "No source could have done this part, because no source "
                    "holds all three tables. The join always happens "
                    "somewhere, and here it happens in the engine."
                ),
                plain=(
                    "The sources are done; the rest happens in the engine. "
                    "The workers apply the filter the CSV source could not: "
                    "of 600 million returns moved, 60 million are damaged "
                    "and 540 million are discarded. Then they join 2,000 "
                    "million orders, 8 million customers and 60 million "
                    "returns, shuffling rows between workers by join key. "
                    "One million rows come out. A join across systems cannot "
                    "be pushed down to any one of them, so the engine needs "
                    "the memory and CPU for it."
                ),
                standard=(
                    "No source is lit: the join runs at the engine. First "
                    "the leftover filter. reason = 'damaged' keeps 60 "
                    "million of the 600 million returns that were shipped, "
                    "so 540 million rows crossed the network only to be "
                    "discarded. Then the workers join 2,000 million orders "
                    "with 8 million customers and 60 million returns, "
                    "exchanging rows among themselves by join key, and 1 "
                    "million rows survive. This is the other half of the "
                    "honest cost. Pushdown moves filters to the data; a join "
                    "between systems cannot be pushed to either, so it "
                    "happens somewhere, and that somewhere is the workers' "
                    "memory. It is why the engine is a cluster and not one "
                    "server."
                ),
                technical=(
                    "Engine-side ScanFilter on returns: 60 M kept, 540 M "
                    "discarded (all from the no-pushdown source). "
                    "Partitioned hash joins across 4 workers with exchanges "
                    "between stages: 2,000 M x 8 M x 60 M in, 1 M out "
                    "(illustrative selectivities). Sources idle; no further "
                    "source I/O. Memory, not storage, bounds this stage."
                ),
                expert=(
                    "Engine: filter drops 540 M of 600 M CSV rows; hash "
                    "joins, 1 M rows out. Sources idle."
                ),
            ),
            active_regions=["coordinator", *WORKERS],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=discarded,
            rows_joined_m=ROWS_JOINED_M,
            result_rows=0,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=68_000,
            cycle_cost=3,
            **everything,
        ),
        QueryState(
            step=8,
            phase="result",
            label="65 rows returned to the client",
            description=L(
                novice=(
                    "The workers add up the matched rows by customer segment "
                    "and by week: five segments, thirteen weeks, so 65 lines "
                    "of totals. Those 65 lines go back through the "
                    "coordinator to the analyst's screen. The question "
                    "covered 24.64 billion rows in three different systems, "
                    "and the answer is a table that fits on one page. The "
                    "analyst did not need to know where any of the data "
                    "was, and nobody had to build a copy of it first."
                ),
                plain=(
                    "The workers aggregate the joined rows by segment and "
                    "week: 5 segments x 13 weeks = 65 rows. The result goes "
                    "back to the client through the coordinator. A question "
                    "over 24,640 million rows in three systems returns 65 "
                    "rows, and the client saw one SQL endpoint the whole "
                    "time."
                ),
                standard=(
                    "The final stage aggregates the 1 million joined rows by "
                    "segment and week, 5 x 13 = 65 rows, and the coordinator "
                    "returns them to the client. The coordinator is on the "
                    "path here in a way it was not during the scans: it "
                    "took the question in and it hands the answer back. "
                    "Between those two moments the data moved between "
                    "sources and workers without passing through it."
                ),
                technical=(
                    "Final aggregation (GROUP BY segment, week): 65 rows. "
                    "Returned via the coordinator on the client protocol; "
                    "recent Trino releases can instead spool large results "
                    "to object storage for the client to fetch directly."
                ),
                expert="Aggregate to 65 rows; returned via coordinator.",
            ),
            active_regions=["client", "coordinator", *WORKERS],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=discarded,
            rows_joined_m=ROWS_JOINED_M,
            result_rows=RESULT_ROWS,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=70_000,
            cycle_cost=1,
            **everything,
        ),
        QueryState(
            step=9,
            phase="done",
            label="Ledger closed: 4,910 GB at rest, 138 GB moved, 0 copied",
            description=L(
                novice=(
                    "The query is finished, and the books balance. Of 24.64 "
                    "billion rows the question covered, 22.03 billion never "
                    "left the systems they live in, and 2.61 billion "
                    "travelled to the engine. In bytes, 138 gigabytes moved "
                    "out of 4,910 at rest, under three percent. The amount "
                    "copied into a warehouse beforehand is zero, as it was "
                    "at every step. The three sources are exactly as they "
                    "were, each still the only copy of its data, so there "
                    "is nothing to keep in step and nothing going stale. "
                    "The price was real: the text files had to be shipped "
                    "whole, and the join needed four servers' worth of "
                    "memory. If the same question is asked every hour, that "
                    "price is paid every hour."
                ),
                plain=(
                    "Ledger closed. Rows: 24,640 million in scope = 22,032 "
                    "million left at the sources + 2,608 million moved. "
                    "Bytes: 138.32 GB moved of 4,910 GB at rest (2.8%). "
                    "Copied to a warehouse: 0. The sources are unchanged "
                    "and remain the only copies, so there is no pipeline to "
                    "maintain and no stale duplicate. The cost was the CSV "
                    "scan and the engine-side join, and a repeated query "
                    "pays it again each time."
                ),
                standard=(
                    "The ledger closes. In rows, 24,640 million in scope "
                    "equals 22,032 million left at the sources plus 2,608 "
                    "million moved to the engine. In bytes, 138.32 GB "
                    "crossed the network out of 4,910 GB at rest, 2.8%, and "
                    "the amount copied into a warehouse first is 0, as on "
                    "every step. Each source is still the single copy of its "
                    "data: no load job to run, nothing to drift. The costs "
                    "were paid in the open. One source shipped everything, "
                    "the join took cluster memory, and the engine keeps "
                    "nothing, so the same query tomorrow moves the same "
                    "138 GB again unless a cache or a materialized view is "
                    "put in front of it."
                ),
                technical=(
                    "Closed: 24,640 = 22,032 + 2,608 M rows; 138.32 GB "
                    "moved / 4,910 GB at rest = 2.8%; copiedToWarehouseGb = "
                    "0 throughout; 2,158 / 2,158 splits. Engine is "
                    "stateless across queries: repeat cost is identical "
                    "absent caching or materialized views. Timings "
                    "illustrative."
                ),
                expert=(
                    "22,032 M left + 2,608 M moved = 24,640 M. 138.32 GB of "
                    "4,910 GB. Copied: 0."
                ),
            ),
            active_regions=["client", "src-lake", "object-store", "src-db", "src-files"],
            rows_in_scope_m=scope,
            rows_discarded_at_engine_m=discarded,
            rows_joined_m=ROWS_JOINED_M,
            result_rows=RESULT_ROWS,
            sources_with_pushdown=pushed,
            splits_planned=splits,
            workers_scanning=0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided,
            elapsed_ms=70_500,
            cycle_cost=1,
            **everything,
        ),
    ]
