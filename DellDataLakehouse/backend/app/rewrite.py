"""Fix the source, not the query: the CSV returns table rewritten once (DCI-304).

Pure arithmetic and data: no IO, no clock, no randomness. The engine's trace
says what a source without pushdown costs. This module answers the question
that follows: what if that one table were rewritten once as an Apache Iceberg
table, partitioned by the column the query filters on, and the federated query
kept as it is?

``engine.simulate()`` is not touched. The second trace is built here from the
engine's own per-source arithmetic (``rows_moved_m``, ``moved_mb``,
``splits_for`` and the rest take a ``Source``) and its own step times.

Timing follows the twin's own pace and nothing else:

* the lake pace is what the orders scan shows, ``48 GB / 8.4 s``;
* the CSV pace is what the returns scan shows, ``90 GB / 43 s``;
* the rewritten table is scanned at the lake pace; every other step keeps the
  time the engine gave it, the join included. The join in the default trace
  also runs the filter over 600 M shipped rows, so keeping its 13 s understates
  the saving.

Estimates, labelled in the answer and on the page: 8 bytes a row crossing
(``order_id`` only; ``reason`` comes from the partition), 30 bytes a row at
rest in Parquet, a write pace of 2 GB/s, and three years of daily exports
behind the 600 M rows. Every table size and step time is illustrative, as in
the engine.

From the documentation, opened on 2026-12-19 (``SOURCE_REFS``): Trino's
``system.migrate`` moves a Hive table to Iceberg in place only when its data
files are Parquet, ORC or Avro, so a CSV table has to be rewritten, for
example with ``CREATE TABLE AS`` and the ``partitioning`` table property; an
identity partition is the column name; dynamic filtering skips data a join
would discard. Dynamic filtering is named as the next lever and not modelled.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

from pydantic import Field

from twinkit.models import CamelModel

from .anatomy import ANATOMY
from .engine import (
    CUSTOMERS,
    ORDERS,
    RESULT_ROWS,
    RETURNS,
    ROWS_JOINED_M,
    SQL,
    WORKERS,
    Source,
    at_rest_gb,
    moved_gb,
    moved_mb,
    rows_discarded_at_engine_m,
    rows_kept_by_engine_m,
    rows_left_m,
    rows_moved_m,
    simulate,
    splits_for,
)
from .exchange import NARROW_RETURNS_BYTES_PER_ROW
from .leveling import L
from .models import LakehouseAnatomy, LakehouseRegion, QueryState, SourceLedger

# --- the rewritten table -----------------------------------------------------

#: Estimate: bytes a row that cross once only ``order_id`` is read (a BIGINT).
#: The same figure the join panels use for a projected returns row.
MOVED_BYTES_PER_ROW = NARROW_RETURNS_BYTES_PER_ROW
#: Estimate: bytes a row at rest in Parquet, against 150 as CSV text.
PARQUET_BYTES_PER_ROW = 30
#: Estimate: how fast the workers write Parquet back to object storage.
WRITE_GB_PER_S = 2
#: Estimate: the 600 M rows are three years of daily exports.
EXPORT_YEARS = 3
#: The reason column has ten values in the engine's example: 1 row in 10 is
#: 'damaged' (``RETURNS.engine_keep_num / engine_keep_den``).
REGION_ID = "src-returns"

RETURNS_ICEBERG = replace(
    RETURNS,
    name="lakehouse.sales.returns",
    system="Apache Iceberg table (Parquet) on Dell object storage, partitioned by reason",
    region_id=REGION_ID,
    bytes_per_row=PARQUET_BYTES_PER_ROW,
    pushdown=True,
    mechanism=(
        "Partition pruning from Iceberg metadata: the table is partitioned by "
        "reason, so 1 partition of 10 is opened, and only order_id is read "
        "from it. Rewritten once from the CSV export (estimate)."
    ),
    keep_num=RETURNS.engine_keep_num,
    keep_den=RETURNS.engine_keep_den,
    moved_bytes_per_row=MOVED_BYTES_PER_ROW,
    engine_keep_num=1,
    engine_keep_den=1,
)

#: In the order the trace scans them, as in the engine.
SOURCES: tuple[Source, ...] = (ORDERS, CUSTOMERS, RETURNS_ICEBERG)

SQL_ICEBERG = SQL.replace(
    "JOIN   exports.legacy.returns   AS r   -- CSV files in a data lake",
    "JOIN   lakehouse.sales.returns  AS r   -- Iceberg, partitioned by reason",
)

SOURCE_REFS = (
    ("Trino documentation, Iceberg connector (system.migrate needs Parquet, ORC or Avro files; "
     "CREATE TABLE AS; the partitioning and sorted_by table properties)",
     "https://trino.io/docs/current/connector/iceberg.html"),
    ("Dell Data Analytics Engine documentation, Iceberg connector (the same migrate rule)",
     "https://dell.starburst.io/latest/connector/iceberg.html"),
    ("Trino documentation, CREATE TABLE AS",
     "https://trino.io/docs/current/sql/create-table-as.html"),
    ("Trino documentation, Dynamic filtering (named, not modelled)",
     "https://trino.io/docs/current/admin/dynamic-filtering.html"),
)


# --- the pace, read off the engine's own trace -------------------------------


def _step_ms(trace: list[QueryState]) -> list[int]:
    """How long each step took: its clock minus the step before."""
    return [0] + [b.elapsed_ms - a.elapsed_ms for a, b in zip(trace, trace[1:])]


def paces() -> tuple[Fraction, Fraction]:
    """(lake, CSV) scan paces in MB per ms, which is GB per s, from the trace."""
    took = _step_ms(simulate())
    # Steps 4 and 6 are the orders scan and the returns scan.
    return Fraction(moved_mb(ORDERS), took[4]), Fraction(moved_mb(RETURNS), took[6])


def scan_ms_rewritten() -> int:
    """The rewritten table's scan at the lake pace, to the nearest ms."""
    lake, _ = paces()
    return round(Fraction(moved_mb(RETURNS_ICEBERG)) / lake)


# --- the ledger --------------------------------------------------------------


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


def _after(scanned: int) -> dict[str, float | int]:
    done = SOURCES[:scanned]
    return dict(
        rows_left_at_source_m=sum(rows_left_m(s) for s in done),
        rows_moved_to_engine_m=sum(rows_moved_m(s) for s in done),
        moved_to_engine_gb=sum(moved_mb(s) for s in done) / 1000,
        splits_done=sum(splits_for(s) for s in done),
    )


def at_rest_total_gb() -> int:
    return sum(at_rest_gb(s) for s in SOURCES)


# --- the map -----------------------------------------------------------------

_RETURNS_REGION = L(
    standard=(
        "The returns table after the rewrite: an Apache Iceberg table of "
        "Parquet files on the same Dell object storage as the orders, "
        "partitioned by reason. The query's filter on reason now picks 1 "
        "partition of 10 from the table's metadata, and only order_id is read "
        "from it: 60 million rows and about 0.48 GB cross, out of about 18 GB "
        "at rest. The old system still exports CSV; each day's export has to "
        "be appended here. The 8 and 30 bytes a row are estimates."
    ),
    novice=(
        "This is the returns data after it has been tidied up once. It used "
        "to be plain text, which has to be read from start to finish. Now it "
        "is kept in the same organised form as the orders, sorted into ten "
        "groups by the reason for the return. A question about damaged goods "
        "opens one group and leaves the other nine alone, and it only takes "
        "the one column it needs. The old system still writes text files "
        "every day, so each day's new rows have to be added to this table. "
        "The sizes shown are estimates."
    ),
    expert=(
        "Iceberg/Parquet on object storage, partitioning = ARRAY['reason']. "
        "1 of 10 partitions, order_id only: 60 M rows, 0.48 GB of 18 GB "
        "(estimates). Daily append from the CSV export."
    ),
)


def anatomy() -> LakehouseAnatomy:
    """The same map with the CSV block replaced, in place, by the new table."""
    regions = [
        LakehouseRegion(
            id=REGION_ID, kind="lake", label="Iceberg table · returns",
            x=r.x, y=r.y, w=r.w, h=r.h, description=_RETURNS_REGION,
        )
        if r.id == RETURNS.region_id else r
        for r in ANATOMY.regions
    ]
    return ANATOMY.model_copy(update={"regions": regions})


# --- the trace ---------------------------------------------------------------


def simulate_rewritten() -> list[QueryState]:
    """The same query with ``returns`` read from the rewritten table."""
    base = simulate()
    took = _step_ms(base)
    took[6] = scan_ms_rewritten()
    clock = [sum(took[: i + 1]) for i in range(len(took))]

    scope = sum(s.rows_m for s in SOURCES)
    avoided = at_rest_total_gb()
    splits = sum(splits_for(s) for s in SOURCES)
    pushed = sum(1 for s in SOURCES if s.pushdown)
    discarded = sum(rows_discarded_at_engine_m(s) for s in SOURCES)
    everything = _after(len(SOURCES))
    moved = everything["moved_to_engine_gb"]
    r = RETURNS_ICEBERG

    def state(i: int, *, label: str | None = None, description: str | None = None,
              active: list[str] | None = None, scanned: int, planned: bool = True,
              **fields: int) -> QueryState:
        b = base[i]
        return QueryState(
            step=i,
            phase=b.phase,
            label=label or b.label,
            description=description or b.description,
            active_regions=b.active_regions if active is None else active,
            rows_in_scope_m=scope if planned else 0,
            sources_with_pushdown=fields.get("pushed", pushed if i >= 3 else 0),
            splits_planned=splits if planned else 0,
            workers_scanning=b.workers_scanning,
            rows_discarded_at_engine_m=discarded if i >= 7 else 0,
            rows_joined_m=ROWS_JOINED_M if i >= 7 else 0,
            result_rows=RESULT_ROWS if i >= 8 else 0,
            copied_to_warehouse_gb=0,
            warehouse_copy_avoided_gb=avoided if planned else 0,
            elapsed_ms=clock[i],
            cycle_cost=fields.get("cycle_cost", b.cycle_cost),
            **_after(scanned),
        )

    return [
        state(
            0, scanned=0, planned=False,
            label="Data at rest in two systems, the returns rewritten into the lake",
            description=L(
                novice=(
                    "This is the same question as before, asked after one "
                    "repair. The returns used to be plain text files, and "
                    "plain text has to be read from the first line to the "
                    "last. They have now been rewritten, once, into the same "
                    "organised kind of table as the orders, and sorted into "
                    "groups by the reason for the return. So the data sits in "
                    "two places now: the orders and the returns on Dell "
                    "object storage, and the customers in the sales "
                    "database. Nothing has been copied into a warehouse, and "
                    "that counter still reads zero. The rewrite itself is "
                    "counted separately on this page, because it did cost "
                    "something."
                ),
                plain=(
                    "The same three tables, with one change made beforehand. "
                    "The returns (600 million rows) are no longer CSV text: "
                    "they were rewritten once as an Apache Iceberg table, "
                    "split into partitions by the reason for the return, and "
                    "they take about 18 GB where the text took 90 GB. Orders "
                    "(24 billion rows, 4.8 TB) are Iceberg as before and "
                    "customers (40 million rows) are in PostgreSQL. About "
                    "4.84 TB is at rest. The warehouse copy is still never "
                    "made and still reads 0. The 18 GB is an estimate."
                ),
                standard=(
                    "The data is at rest in two systems. Orders are an Apache "
                    "Iceberg table of 24 billion rows and 4.8 TB on Dell "
                    "object storage, as before. Customers, 40 million rows, "
                    "are in PostgreSQL. Returns, 600 million rows, were CSV "
                    "files; they have been rewritten once as an Iceberg "
                    "table on the same object storage, partitioned by "
                    "reason, about 18 GB at an estimated 30 bytes a row. "
                    "That rewrite is a copy of one table inside the lake, "
                    "counted on this page, and not a warehouse load: the "
                    "warehouse copy is still drawn dashed and never made. "
                    "Sizes are illustrative."
                ),
                technical=(
                    "Idle. Two catalogs: lakehouse (Iceberg/Parquet on S3 "
                    "object storage: orders, 24,000 M rows, 4,800 GB, 36 "
                    "monthly partitions; returns, 600 M rows, about 18 GB at "
                    "30 B a row, partitioning = ARRAY['reason'], 10 values) "
                    "and crm (PostgreSQL over JDBC, 40 M rows, 20 GB). 4,838 "
                    "GB at rest. copiedToWarehouseGb = 0. The one-time "
                    "rewrite read 90 GB of CSV and wrote 18 GB (estimate)."
                ),
                expert=(
                    "Idle. Iceberg 4.8 TB + Iceberg returns 18 GB (est.) + "
                    "PostgreSQL 20 GB at rest. Copied: 0."
                ),
            ),
        ),
        state(
            1, scanned=0, planned=False,
            description=L(
                novice=(
                    "Someone sends in the question, written in SQL, the "
                    "usual language for asking a database something. The "
                    "coordinator is the part that receives it. It reads the "
                    "question, checks that it makes sense, and looks up "
                    "where each of the three tables lives. Two of them, "
                    "orders and returns, are now in the same place and are "
                    "reached the same way. The third, customers, is in the "
                    "sales database. So the engine needs two kinds of "
                    "adapter where it needed three before. Nobody has asked "
                    "any system for a single row yet."
                ),
                plain=(
                    "The client sends one SQL statement to the coordinator, "
                    "which parses it and works out which connector reaches "
                    "each table. A connector is the plug-in for one kind of "
                    "source. Orders and returns are both Iceberg tables in "
                    "the lakehouse catalog now, so one connector serves "
                    "both, and PostgreSQL serves customers. It is still a "
                    "federated query: one statement over two systems. No "
                    "rows have been requested."
                ),
                standard=(
                    "The client submits one SQL statement to the coordinator. "
                    "The coordinator parses it, checks it, and resolves each "
                    "three-part table name to a connector. The statement now "
                    "names two catalogs where it named three: orders and "
                    "returns are both in the lakehouse catalog and both go "
                    "through the Iceberg connector, and customers go through "
                    "PostgreSQL. The Hive connector over CSV is no longer in "
                    "the query. It is still federated: one statement, two "
                    "systems, joined as if they were one. No source has been "
                    "asked for a row yet."
                ),
                technical=(
                    "Parse and analyse. Three tables, two catalogs: "
                    "lakehouse.sales.orders and lakehouse.sales.returns "
                    "(Iceberg connector), crm.public.customers (PostgreSQL "
                    "connector). exports.legacy.returns and the Hive "
                    "connector drop out of the statement. No splits, no "
                    "remote query issued."
                ),
                expert=(
                    "Parse. Two catalogs, two connectors (Iceberg, "
                    "PostgreSQL). No I/O."
                ),
            ),
        ),
        state(
            2, scanned=0,
            description=L(
                novice=(
                    "The coordinator now makes a plan: which parts of the "
                    "work each of the four workers will do, and in what "
                    "order. It also counts what is in play, which is 24,640 "
                    "million rows, the same as before, because rewriting a "
                    "table does not change how many rows it has. What "
                    f"changed is the reading work. It is cut into {splits:,} "
                    "pieces where the text files needed 2,158, because far "
                    "less of the returns table will have to be read. So far "
                    "the coordinator has looked only at descriptions of the "
                    "tables, not at the data."
                ),
                plain=(
                    "The optimizer builds a distributed plan: scans first, "
                    "then the joins, then the totals. The scope is the same "
                    f"24,640 million rows, now {avoided:,} GB at rest "
                    "because the returns take less room as Parquet. The scan "
                    f"work is {splits:,} splits of 64 MB, against 2,158 with "
                    "the CSV files. The returns table also has statistics "
                    "now, which an Iceberg table keeps in its metadata. Only "
                    "metadata has been read."
                ),
                standard=(
                    "The optimizer turns the statement into a distributed "
                    "plan: scans at the leaves, the joins and the aggregate "
                    "above them. The scope is fixed here at 24,640 million "
                    f"rows, as before, and {avoided:,} GB at rest, 72 GB "
                    "less than with the CSV files because the returns are "
                    "about 18 GB as Parquet. The scans are divided into "
                    f"{splits:,} splits where the CSV design needed 2,158: "
                    "the returns scan fell from 1,407 splits to 8. An "
                    "Iceberg table carries statistics in its metadata, so "
                    "the optimizer can also cost the join that touches "
                    "returns. So far the coordinator has read metadata and "
                    "nothing else."
                ),
                technical=(
                    "Plan. Scope 24,640 M rows, "
                    f"{avoided:,} GB at rest (4,800 + 20 + 18). {splits:,} "
                    "splits at 64 MB: 750 orders, 1 JDBC, 8 returns (480 MB "
                    "after pruning and projection; 1,407 as CSV). Iceberg "
                    "metadata gives the returns table statistics, so join "
                    "reordering is no longer blocked on it."
                ),
                expert=(
                    f"Plan. 24,640 M rows, {avoided:,} GB, {splits:,} splits "
                    "(750 + 1 + 8)."
                ),
            ),
        ),
        state(
            3, scanned=0,
            label="Predicates pushed down: all three tables accept",
            active=["coordinator", "catalog", ORDERS.region_id, CUSTOMERS.region_id, r.region_id],
            description=L(
                novice=(
                    "Before any data is read, each table is asked how much "
                    "of the question it can answer for itself. Last time two "
                    "said yes and the text files said no. This time all "
                    "three say yes. The orders can skip every month outside "
                    "the three being asked about. The customer database can "
                    "pick out its own European customers. And the returns, "
                    "now sorted into ten groups by reason, can hand over "
                    "just the group for damaged goods. The filter that the "
                    "engine had to run by itself last time is now answered "
                    "by the table's own index of what it holds."
                ),
                plain=(
                    "Each connector is offered the filter on its table. "
                    "Iceberg prunes the orders to 3 of 36 monthly partitions "
                    "and reads 3 columns. PostgreSQL takes region = 'EMEA' "
                    "as a WHERE clause. The returns table is now partitioned "
                    "by reason, so reason = 'damaged' selects 1 partition "
                    "of 10 from metadata, and only order_id needs reading. "
                    "All three tables accept their filter, and nothing is "
                    "left for the engine to filter afterwards."
                ),
                standard=(
                    "Each connector is offered the predicates on its table "
                    "and reports which it can apply at the source. Iceberg "
                    "applies the date range to the orders table's metadata: "
                    "3 of 36 monthly partitions survive and 3 columns are "
                    "read. PostgreSQL takes region = 'EMEA' in the SQL it is "
                    "sent. The returns table is the one that changed. It is "
                    "partitioned by reason, so reason = 'damaged' is "
                    "answered from metadata: 1 partition of 10 is opened, "
                    "and because the partition value is the reason, only "
                    "order_id has to be read from the files. Three of three "
                    "accept. No filter is left in the plan for the engine."
                ),
                technical=(
                    "Pushdown. orders: partition pruning 3/36 on "
                    "month(order_date), projection 3/25 columns. customers: "
                    "region = 'EMEA' in the remote SQL. returns: identity "
                    "partition on reason, 1/10 partitions, projection to "
                    "order_id (8 B a row, estimate). sourcesWithPushdown = "
                    "3; no residual filter above the returns scan."
                ),
                expert=(
                    "Pushdown 3/3: orders 3/36 partitions, customers remote "
                    "WHERE, returns 1/10 partitions, order_id only."
                ),
            ),
        ),
        state(4, scanned=1),
        state(5, scanned=2),
        state(
            6, scanned=3, cycle_cost=1,
            label="The rewritten returns table: one partition read, one column moved",
            active=["coordinator", *WORKERS, "network", r.region_id, "object-store"],
            description=L(
                novice=(
                    "Last time this was the slow part: every line of the "
                    "returns, 90 gigabytes, had to be carried to the engine "
                    "so the engine could throw nine tenths of it away. Now "
                    "the workers open one group out of ten, the damaged "
                    "goods, and take one column from it, the order number. "
                    "That is 60 million rows and about half a gigabyte, and "
                    "it takes a fraction of a second where the text took 43 "
                    "seconds. The other 540 million rows are never touched. "
                    "The half gigabyte assumes each order number takes 8 "
                    "bytes, which is an estimate."
                ),
                plain=(
                    "The workers read the returns table from object "
                    "storage. Partition pruning leaves 540 million rows "
                    "where they are and 60 million are read, one column "
                    "each: about 0.48 GB crosses the network, where the CSV "
                    "files sent 90 GB. At the pace the orders scan showed "
                    "(48 GB in 8.4 s) that takes about 0.08 s; the CSV scan "
                    "took 43 s. The 8 bytes a row is an estimate."
                ),
                standard=(
                    "The four workers read the returns table as Parquet "
                    "from object storage. Pruning decided at planning time "
                    "means 9 of 10 partitions are never opened: 540 million "
                    "rows stay at the source. The other 60 million are read, "
                    "order_id only, at an estimated 8 bytes a row: 0.48 GB "
                    "crosses the network where the CSV files shipped 90 GB. "
                    "At the pace of the orders scan, 48 GB in 8.4 s, this "
                    "scan takes 84 ms where the CSV scan took 43 s. The "
                    "returns are now under 1% of the bytes moved; the orders "
                    "are 98%. The source that shipped everything ships "
                    "least."
                ),
                technical=(
                    "Scan lakehouse.sales.returns. 1/10 partitions, 60 M "
                    "rows, order_id (8 B, estimate): 480 MB, 8 splits, "
                    "rowsLeftAtSource += 540 M. Timed at the lake pace "
                    "from this trace (48 GB / 8.4 s = 5.71 GB/s): 84 ms "
                    "against 43,000 ms for the CSV scan at 2.09 GB/s. "
                    "Cumulative moved 48.8 GB: orders 98.4%, customers "
                    "0.7%, returns 1.0%."
                ),
                expert=(
                    "Returns scan: 60 M rows, 0.48 GB, 84 ms. Moved so far "
                    "48.8 GB."
                ),
            ),
        ),
        state(
            7, scanned=3,
            label="The join happens at the engine, with nothing to discard first",
            description=L(
                novice=(
                    "The sources have gone quiet again, and the workers do "
                    "the matching in their own memory, as before: each "
                    "return with its order, each order with its customer. "
                    "What is missing is the wasted step. Last time the "
                    "workers first had to throw away 540 million returns "
                    "that were shipped for nothing. This time every row that "
                    "arrived was wanted, so that counter reads zero. The "
                    "matching itself is the same work and still needs the "
                    "workers' memory, and one million matched rows come out. "
                    "The time shown for this step is the old one, which is "
                    "probably too long now."
                ),
                plain=(
                    "No source is lit: the join runs at the engine. There "
                    "is no leftover filter this time, because the returns "
                    "table filtered itself, so 0 rows are discarded where "
                    "540 million were. The workers join 2,000 million "
                    "orders, 8 million customers and 60 million returns, "
                    "and 1 million rows survive. The join still needs the "
                    "cluster's memory. Its 13 s is kept from the first "
                    "trace, which included the filter, so it overstates "
                    "this step."
                ),
                standard=(
                    "No source is lit: the join runs at the engine. The "
                    "leftover filter is gone. Every one of the 60 million "
                    "returns rows that crossed is a damaged return, so rows "
                    "discarded at the engine is 0 where it was 540 million. "
                    "The workers then join 2,000 million orders with 8 "
                    "million customers and 60 million returns, exchanging "
                    "rows by join key, and 1 million rows survive, as "
                    "before. The rewrite removed the waste before the join "
                    "and left the join itself where it was: a join between "
                    "systems still happens in the workers' memory. The 13 s "
                    "shown is the first trace's step time, kept unchanged; "
                    "that step also filtered 600 million rows, so the real "
                    "figure here would be lower."
                ),
                technical=(
                    "Join at the engine. No residual filter: "
                    "rowsDiscardedAtEngine = 0 (540 M with CSV). Inputs "
                    "2,000 M orders, 8 M customers, 60 M returns at 8 B; "
                    "output 1 M rows. Step time 13,000 ms carried over from "
                    "the default trace, which is an upper bound here since "
                    "that step also filtered 600 M rows."
                ),
                expert=(
                    "Join: no residual filter, 0 discarded, 1 M rows out. "
                    "13 s carried over."
                ),
            ),
        ),
        state(8, scanned=3),
        state(
            9, scanned=3,
            label=f"Ledger closed: {avoided:,} GB at rest, {moved:g} GB moved, 0 copied",
            active=["client", ORDERS.region_id, "object-store", CUSTOMERS.region_id, r.region_id],
            description=L(
                novice=(
                    "The books balance again. Of 24,640 million rows, "
                    "22,572 million stayed where they live and 2,068 "
                    "million travelled to the engine. In size, under 49 "
                    "gigabytes moved where 138 did before, and the query "
                    "took about 28 seconds where it took about 70. Nothing "
                    "was copied into a warehouse. The repair was not free: "
                    "the text files had to be read once, all 90 gigabytes, "
                    "and about 18 gigabytes written back as the new table. "
                    "That one job costs a little more than one query saves, "
                    "so it has paid for itself by the second time the "
                    "question is asked. Most of what still moves is the "
                    "orders."
                ),
                plain=(
                    "The ledger closes: 24,640 million rows in scope, "
                    "22,572 million left at the sources, 2,068 million "
                    "moved. In bytes, 48.8 GB crossed the network, down "
                    "from 138.32 GB, and the query finished in 27.6 s "
                    "where it took 70.5 s. The rewrite read 90 GB once and "
                    "wrote about 18 GB into the lake, about 52 s of work, "
                    "and each query saves about 43 s, so it is paid back "
                    "during the second query. The orders scan, 48 GB, is "
                    "now nearly all of the traffic."
                ),
                standard=(
                    "The ledger closes. In rows, 24,640 million in scope "
                    "equals 22,572 million left at the sources plus 2,068 "
                    f"million moved. In bytes, 48.8 GB crossed out of "
                    f"{avoided:,} GB at rest, 1.0%, where the CSV design "
                    "moved 138.32 GB, and the query ends at 27.6 s where it "
                    "ended at 70.5 s. Copied into a warehouse: 0, as on "
                    "every step. The rewrite was a copy of one table inside "
                    "the lake, made once: 90 GB read at the CSV pace, 43 s, "
                    "and about 18 GB written, 9 s at an estimated 2 GB/s. "
                    "Each query now saves 42.9 s and 89.52 GB, so the 52 s "
                    "is paid back during the second run. What is left is "
                    "the orders scan, 48 of the 48.8 GB. The next lever is "
                    "a different one, dynamic filtering on order_id, and it "
                    "is not modelled here."
                ),
                technical=(
                    "Ledger: 24,640 = 22,572 + 2,068 M rows. Moved 48.80 GB "
                    f"of {avoided:,} at rest (138.32 with CSV, -64.7%). "
                    "Elapsed 27,584 ms (70,500). Rewrite, once: read 90 GB "
                    "at 2.09 GB/s = 43 s, write 18 GB at 2 GB/s (estimate) "
                    "= 9 s; saving 42.916 s and 89.52 GB a query; payback "
                    "1.21 queries in time, 1.21 in bytes crossing (108 GB "
                    "once). Residual: orders 48 GB, 98.4% of bytes; join "
                    "13 s is the longest step. Dynamic filtering not "
                    "modelled."
                ),
                expert=(
                    "Closed. 48.8 GB moved, 27.6 s, 0 copied. Rewrite 52 s "
                    "once; payback 1.21 queries."
                ),
            ),
        ),
    ]


# --- the rewrite and its payback ---------------------------------------------


class Rewrite(CamelModel):
    """The one-time job, and what each later query gets back for it."""

    read_gb: float
    write_gb: float           # estimate
    read_s: float
    write_s: float            # estimate
    seconds: float
    # Bytes that cross the network once for the rewrite: the CSV in, Parquet out.
    crossing_gb: float
    saved_gb_per_query: float
    saved_s_per_query: float
    payback_queries: float          # seconds / seconds saved per query
    payback_queries_by_bytes: float  # crossing_gb / GB saved per query
    # The run during which the rewrite has paid for itself.
    pays_back_on_run: int
    # The export keeps landing as CSV: one day's rows, appended.
    daily_append_rows: int
    daily_append_read_gb: float
    daily_append_write_gb: float


class CompareRow(CamelModel):
    label: str
    today: str
    after: str
    estimate: bool = False


class Assumption(CamelModel):
    label: str
    value: str
    basis: str


class WriteRateRow(CamelModel):
    """The payback at another write pace, to show what the estimate moves."""

    write_gb_per_s: float
    seconds: float
    payback_queries: float
    pays_back_on_run: int


class SourceRef(CamelModel):
    label: str
    url: str


class RewriteResponse(CamelModel):
    """``GET /api/rewrite``: the counterfactual, complete, with no parameters."""

    title: str
    note: str
    next_lever: str
    trace: list[QueryState]
    ledger: list[SourceLedger]
    sql: str
    anatomy: LakehouseAnatomy
    rewrite: Rewrite
    comparison: list[CompareRow]
    assumptions: list[Assumption]
    write_rates: list[WriteRateRow]
    # Share of the bytes moved, per source id, after the rewrite, in percent.
    traffic_share_pct: dict[str, float] = Field(default_factory=dict)
    sources: list[SourceRef] = Field(default_factory=list)


def _ceil(x: Fraction) -> int:
    return -(-x.numerator // x.denominator)


def rewrite_cost(write_gb_per_s: Fraction | int = WRITE_GB_PER_S) -> Rewrite:
    """The one-time rewrite and its payback, in exact fractions until the end."""
    _, csv_pace = paces()
    base, after = simulate(), simulate_rewritten()
    read_mb = Fraction(moved_mb(RETURNS))
    write_mb = Fraction(RETURNS_ICEBERG.rows_m * PARQUET_BYTES_PER_ROW)
    read_ms = read_mb / csv_pace
    write_ms = write_mb / Fraction(write_gb_per_s)
    total_ms = read_ms + write_ms
    saved_ms = Fraction(base[-1].elapsed_ms - after[-1].elapsed_ms)
    saved_mb = read_mb - moved_mb(RETURNS_ICEBERG)
    crossing_mb = read_mb + write_mb
    payback = total_ms / saved_ms
    # 600 M rows over EXPORT_YEARS years of daily exports.
    daily_rows = round(Fraction(RETURNS.rows_m * 1_000_000, EXPORT_YEARS * 365))
    return Rewrite(
        read_gb=float(read_mb / 1000),
        write_gb=float(write_mb / 1000),
        read_s=round(float(read_ms / 1000), 3),
        write_s=round(float(write_ms / 1000), 3),
        seconds=round(float(total_ms / 1000), 3),
        crossing_gb=float(crossing_mb / 1000),
        saved_gb_per_query=float(saved_mb / 1000),
        saved_s_per_query=float(saved_ms / 1000),
        payback_queries=round(float(payback), 2),
        payback_queries_by_bytes=round(float(crossing_mb / saved_mb), 2),
        pays_back_on_run=_ceil(payback),
        daily_append_rows=daily_rows,
        daily_append_read_gb=round(daily_rows * RETURNS.bytes_per_row / 1e9, 3),
        daily_append_write_gb=round(daily_rows * PARQUET_BYTES_PER_ROW / 1e9, 3),
    )


NOTE = L(
    standard=(
        "This is the same query after one change to one source: the CSV "
        "returns table rewritten once as an Iceberg table partitioned by "
        "reason. It is a copy of one table inside the lake, counted here as "
        "90 GB read and about 18 GB written, and it is not a warehouse load: "
        "the other two tables stay where they are and the warehouse counter "
        "stays at 0. Scan times use the pace this twin's own trace shows, so "
        "the comparison is internal to the twin. The bytes a row, the write "
        "pace and the export history are estimates, listed below with their "
        "values. In Trino a CSV table cannot be migrated to Iceberg in place, "
        "because the migrate procedure needs Parquet, ORC or Avro files, so "
        "the data has to be written again."
    ),
    novice=(
        "The slow part of the question was one pile of plain text files. This "
        "view shows what happens if that pile is tidied once into an "
        "organised table, sorted by the thing people ask about. The question "
        "itself is not changed, and neither are the other two tables. The "
        "tidying is real work, since every line has to be read once and "
        "written out again, so it is counted here and not hidden. After it, "
        "every question is much cheaper, and the saving covers the cost by "
        "the second question. Several of the numbers are estimates, and the "
        "list below says which and what value was assumed."
    ),
    expert=(
        "CSV returns rewritten as Iceberg, partitioning = ARRAY['reason'] "
        "(CTAS; system.migrate needs Parquet/ORC/Avro). Paces from the "
        "trace; 8 B and 30 B a row, 2 GB/s write and the export history are "
        "estimates."
    ),
)

NEXT_LEVER = L(
    standard=(
        "After the rewrite the orders scan is what is left: 48 of the 48.8 GB "
        "moved, and 8.4 s. By the twin's step times the join, 13 s carried "
        "over unchanged, is the longest step. The next lever is a different "
        "one: dynamic filtering, where the engine collects the order_id "
        "values from the small side of the join and uses them to skip orders "
        "data. It only helps where file statistics on order_id can rule files "
        "out, which needs the table sorted or bucketed by it. It is named "
        "here and not modelled."
    ),
    novice=(
        "Once the returns are fixed, nearly everything that still travels is "
        "the orders: 48 of about 49 gigabytes. Making that smaller takes a "
        "different trick. The engine would first collect the order numbers "
        "it actually needs from the small tables, and then skip the parts of "
        "the orders table that cannot contain them. That only works if the "
        "orders are stored in order-number order, so that whole files can be "
        "ruled out. This twin names the trick and does not work out its "
        "numbers."
    ),
    expert=(
        "Residual: orders scan, 48 GB, 8.4 s; join 13 s carried over. Next: "
        "dynamic filtering on order_id (needs sort or bucketing). Not "
        "modelled."
    ),
)


def _gb(x: float) -> str:
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def answer() -> RewriteResponse:
    base, after = simulate(), simulate_rewritten()
    cost = rewrite_cost()
    lake, csv = paces()
    led = ledger()
    total = sum(row.moved_gb for row in led)
    today_r, after_r = RETURNS, RETURNS_ICEBERG
    comparison = [
        CompareRow(label="Rows read from returns",
                   today=f"{rows_moved_m(today_r):,} M", after=f"{rows_moved_m(after_r):,} M"),
        CompareRow(label="Bytes a row that cross",
                   today=str(today_r.moved_bytes_per_row), after=str(after_r.moved_bytes_per_row),
                   estimate=True),
        CompareRow(label="Returns moved",
                   today=f"{_gb(moved_gb(today_r))} GB", after=f"{_gb(moved_gb(after_r))} GB",
                   estimate=True),
        CompareRow(label="Query total moved",
                   today=f"{_gb(base[-1].moved_to_engine_gb)} GB",
                   after=f"{_gb(after[-1].moved_to_engine_gb)} GB", estimate=True),
        CompareRow(label="Rows discarded at the engine",
                   today=f"{base[-1].rows_discarded_at_engine_m:,} M",
                   after=f"{after[-1].rows_discarded_at_engine_m:,} M"),
        CompareRow(label="Sources that accepted the predicate",
                   today=f"{base[-1].sources_with_pushdown} of 3",
                   after=f"{after[-1].sources_with_pushdown} of 3"),
        CompareRow(label="Query time, at the twin's own pace",
                   today=f"{base[-1].elapsed_ms / 1000:.1f} s",
                   after=f"{after[-1].elapsed_ms / 1000:.1f} s", estimate=True),
        CompareRow(label="Returns at rest",
                   today=f"{at_rest_gb(today_r):,} GB", after=f"{at_rest_gb(after_r):,} GB",
                   estimate=True),
        CompareRow(label="Copied to a warehouse first", today="0 GB", after="0 GB"),
    ]
    assumptions = [
        Assumption(label="Bytes a row that cross from the rewritten table",
                   value=f"{MOVED_BYTES_PER_ROW} B",
                   basis="Estimate: order_id alone, a 64-bit integer; reason comes from the partition."),
        Assumption(label="Bytes a row at rest in Parquet",
                   value=f"{PARQUET_BYTES_PER_ROW} B",
                   basis="Estimate, against 150 B as CSV text. It sets the 18 GB and does not change what a query moves."),
        Assumption(label="Write pace",
                   value=f"{WRITE_GB_PER_S} GB/s",
                   basis="Estimate. The table below shows the payback at other paces."),
        Assumption(label="Lake scan pace",
                   value=f"{float(lake):.2f} GB/s",
                   basis="From this twin's trace: the orders scan moves 48 GB in 8.4 s. Illustrative."),
        Assumption(label="CSV scan pace",
                   value=f"{float(csv):.2f} GB/s",
                   basis="From this twin's trace: the returns scan moves 90 GB in 43 s. Illustrative."),
        Assumption(label="Other step times",
                   value="unchanged",
                   basis="The join keeps its 13 s although it no longer filters 600 M rows, so the saving is understated."),
        Assumption(label="Export history",
                   value=f"{EXPORT_YEARS} years, {cost.daily_append_rows:,} rows a day",
                   basis="Estimate: 600 M rows spread evenly. One day's append reads "
                         f"{cost.daily_append_read_gb} GB of CSV."),
    ]
    rates = []
    for rate in (Fraction(1, 2), Fraction(1), Fraction(2), Fraction(4)):
        c = rewrite_cost(rate)
        rates.append(WriteRateRow(write_gb_per_s=float(rate), seconds=c.seconds,
                                  payback_queries=c.payback_queries,
                                  pays_back_on_run=c.pays_back_on_run))
    return RewriteResponse(
        title="Returns rewritten once as Iceberg, partitioned by reason",
        note=NOTE,
        next_lever=NEXT_LEVER,
        trace=after,
        ledger=led,
        sql=SQL_ICEBERG,
        anatomy=anatomy(),
        rewrite=cost,
        comparison=comparison,
        assumptions=assumptions,
        write_rates=rates,
        traffic_share_pct={row.id: round(100 * row.moved_gb / total, 1) for row in led},
        sources=[SourceRef(label=label, url=url) for label, url in SOURCE_REFS],
    )


REWRITE_RESPONSE = answer()
