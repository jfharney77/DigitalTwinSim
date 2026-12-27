# DellDataLakehouse — federated-query digital twin

A digital twin of the **Dell Data Lakehouse** and its **Dell Data Analytics
Engine, powered by Starburst**. Starburst is a commercial distribution of
Trino, the open-source distributed SQL engine: one coordinator that parses,
plans and schedules, and workers that scan and compute. Dell runs it on
PowerEdge R660-based nodes (DDAE660) with Dell S3-compatible object storage
(ECS, ObjectScale or PowerScale) under tables in open formats (Apache
Iceberg, Delta Lake, Hudi), and reaches outside the lake through connectors,
50+ by Dell's count. Dell launched the product in March 2024. Its current
spec sheet (April 2026) is titled **Dell AI Data Platform**, where this
engine sits beside a Spark-based Data Processing Engine, a Data Search Engine
and a Data Orchestration Engine; the support documentation still says Dell
Data Lakehouse.

## The one idea

**The query travels to the data.** The traditional way to ask one question
across several systems is to copy all of them into a warehouse first. A
federated engine holds no data: it sends each source the part of the question
that source can answer, and only matching rows come back.

The trace follows one SQL statement across three sources and keeps a ledger
at the network boundary:

| Source | At rest | Pushdown | Left at source | Moved |
|---|---|---|---|---|
| Iceberg table on Dell object storage | 24,000 M rows, 4,800 GB | partition pruning + column projection | 22,000 M | 2,000 M rows, 48 GB |
| PostgreSQL database | 40 M rows, 20 GB | predicate sent as remote SQL | 32 M | 8 M rows, 0.32 GB |
| CSV files in a data lake | 600 M rows, 90 GB | none | 0 | 600 M rows, 90 GB |

`copiedToWarehouseGb` is the hero counter and exists to be 0 on every step.
`warehouseCopyAvoidedGb` (4,910) is what an extract-and-load design would
have copied first. Of 4,910 GB at rest, 138.32 GB moves.

The costs are in the trace, not hidden:

- **A source without pushdown ships everything.** The CSV table is 1.8% of
  the bytes at rest and 65% of the bytes moved, and its scan is the unique
  longest stage.
- **The join still happens somewhere.** No source holds all three tables, so
  the join runs in worker memory, with no source lit.
- Pushdown is real load on the source database, and the engine keeps nothing
  between queries, so a repeated query pays again.

Table sizes, selectivities, the split size and timings are illustrative. The
mechanisms are the ones Trino documents. The three scans are drawn one after
another; a real engine runs them concurrently. Dynamic filtering is named
and not modelled.

## What it shows

- **Federated query** (`/`) — the trace: idle, parse, plan, pushdown, three
  scans, the engine-side join, the result, the closed ledger. The map carries
  the ledger: once a source is read its scan paths are as wide as the gigabytes
  it moved (48, 0.32 and 90 GB; the 0.32 GB is drawn at a hairline minimum and
  labelled), a bar on each source splits the table into what never left and
  what moved (4,752, 19.68 and 0 GB never left), and the warehouse copy is a
  dashed bar that reads "0 of 4,910 GB copied" on every step. The bars' lengths
  are on a shared log scale; the split inside each is the true share.
- **Inside the lakehouse** (`/#anatomy`) — client, coordinator and catalog,
  four workers, the network strip, three sources with object storage under
  the lake table, and the warehouse copy drawn dashed and never lit.
- **Components & options** (`/#components`) — platform, engine, compute
  nodes, storage, table formats, connectors, pushdown and pruning,
  acceleration, governance, clients, and vendor claims with their basis.
- **Use cases** (`/#usecases`) — joining the lake to a live database without
  an ETL project; finding and fixing the one source that ships everything; a
  governed SQL endpoint for analysts and AI agents.
- **Guided tour** (`/#tour`) — ten narrated beats; signature step
  `query-travels-to-data`.

Deep links: `#phase=<name>`, `#step=N`, `#tour/<stepId>`, `#small-files`,
`#exchange`, `#joins`, `#returns=iceberg`.

## Small files (opt-in, `#small-files`)

The trace treats the Iceberg table as a fixed set of files. A table fed by a
stream gains small files in its newest partition between maintenance runs, and
each query that reads that partition pays to plan and open them.
`backend/app/compaction.py` (`GET /api/compaction`) models the trade:
`J(T) = K/T + a*T/2` with `a = q*f*c*r`, lowest at `T* = sqrt(2K/a)`. In the
worked case (240 files an hour, 120 queries an hour, 80% of them on the new
partition, 0.02 worker-seconds a file, 600 a rewrite) the best interval is
1.61 h at 744 worker-seconds an hour, against 5,555 for a nightly job. A limit
of 2 s extra wait on average forces a rewrite every 50 minutes; that is a
separate bound, not part of the optimum. Every rate is illustrative; manifest
and delete-file growth, and the slowdown a rewrite causes on the query workers,
are not counted. The query trace is unchanged, and the ledger note is worded
"if it reads the new partition" because the traced query filters a past
quarter, which streaming writes would not touch. Operation names are from
<https://iceberg.apache.org/docs/latest/maintenance/> and
<https://trino.io/docs/current/connector/iceberg.html> (both read through a
summary).

## What the join moves (opt-in, `#exchange`)

The source ledger stops at the engine's door. The two joins then move rows from
worker to worker, and `backend/app/exchange.py` (`GET /api/exchange`) counts
it for both of Trino's distributions, with W = 4 workers:

- partitioned: `(W-1)/W x (probe + build)` sent, `build / W` hashed per worker;
- broadcast: `(W-1) x build` sent, the whole build side on every worker.

Broadcast sends less exactly when `W x build < probe + build`. Join 1 (orders
48 GB, customers 0.32 GB) sends 36.24 GB partitioned and 0.96 GB broadcast.
Join 2 (an estimated 400 M joined rows at 32 B, 12.8 GB, with 60 M returns at
150 B, 9 GB) sends 16.35 GB partitioned and 27 GB broadcast; if only
`order_id` were kept from the returns (about 8 B) broadcast would win instead.
The default is partitioned for both (52.59 GB), because Trino caps a broadcast
table at 100 MB (`join_max_broadcast_table_size`). A build side over the
per-worker limit (30% of an assumed 64 GB heap) is refused. The source ledger
and the trace do not change.

Assumed: the joined row width, the narrow returns width, the heap and an even
starting spread of rows. One join order is shown; a real optimizer picks its
own. Compression and dynamic filtering are not modelled. The Trino pages
(cost-based optimizations, general and resource-management properties, dynamic
filtering) were read through a summary.

## Run

```
./DellDataLakehouse/scripts/start_all.sh   # backend :8058, frontend :5231
./DellDataLakehouse/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Vite proxies `/api` to `http://localhost:8058`. The trace endpoint is
`GET /api/query`, returning `QueryResponse`: the trace, the per-source
`ledger` it is computed from, and the `sql` text.

## Where the join happens (opt-in, `#joins`)

The panel above prices one join order. `backend/app/joins.py`
(`GET /api/joins`) asks which order and distribution the planner picks, over
all eight plans: two orders that avoid a cross join, each join partitioned or
broadcast. `spec_join.md` has the model, three lemmas with proofs, the tables
and the differences from the catalog spec; `tools/lakehouse_join_tables.py`
recomputes every table without the backend, and `tests/test_joins.py` compares
the two to the byte.

- Written order, (orders + customers) then returns: 400 M rows between the
  joins. The other order, (orders + returns) then customers: 5 M.
- The returns table has no statistics in this scenario (another system wrote
  the CSV files and nobody ran `ANALYZE`), so the planner keeps the written
  order. Under Trino's 100 MB broadcast cap every join is partitioned: 46.2 GB
  between workers. With statistics it would run the other order: 36.72 GB.
- Customers (0.32 GB), returns (0.48 GB) and the 5 M joined rows (0.16 GB) are
  all over 100 MB, so both orders re-deal the 48 GB of orders. With statistics
  and a 2 GB cap the planner broadcasts the returns: 1.8 GB between workers,
  at 1.92 GB of hash table on every worker.
- Raising the cap alone, without statistics, gives 10.92 GB: customers are
  broadcast, the order stays, and the join that touches returns is partitioned.
- A broadcast sends less while the build side is under probe / (W - 1): 16 GB
  against the orders. One worker's 19.2 GB holds a broadcast of 600 M returns
  rows.

The map draws the plan that runs at the join step: a bar in each worker for the
hash tables it holds and a band between workers as wide as the traffic. The
panel's three switches choose among twelve settings the one answer carries, so
they work with no backend.

From the documentation, opened on 2026-12-17: the fall back to the written
order and to partitioned joins without statistics, the 100 MB cap, the
right-hand table as the build side, which sides Trino may swap, when a Hive
table has statistics, the 30% memory default, and spill (one level, off by
default, described as legacy).

- https://trino.io/docs/current/optimizer/cost-based-optimizations.html
- https://trino.io/docs/current/admin/properties-general.html
- https://trino.io/docs/current/optimizer/statistics.html
- https://trino.io/docs/current/connector/hive.html
- https://trino.io/docs/current/admin/spill.html
- https://trino.io/docs/current/admin/properties-spilling.html
- https://trino.io/docs/current/admin/properties-task.html
- https://dell.starburst.io/latest/optimizer/cost-based-optimizations.html
- https://dell.starburst.io/latest/admin/properties-general.html

Estimates, labelled in the code and on the page: 8 B a returns row after
projection (the panel above keeps the 150 B row, so its totals are larger),
32 B a joined row, 24 B of hash overhead a row, the 64 GB heap, a spill fan-out
of 16, an even spread of rows, and choosing by bytes on the wire alone. The
multi-pass spill count is the textbook Grace hash join's, not Trino's. Dynamic
filtering is not modelled, and the model has no timing.

## Fix the source once (opt-in, `#returns=iceberg`)

The trace's honest cost is the CSV table. `backend/app/rewrite.py`
(`GET /api/rewrite`) plays the same query after that one table is rewritten
once as an Iceberg table partitioned by `reason`, and prices the rewrite. The
"Returns table read by the query" switch in the playback panel swaps the trace,
the ledger, the SQL and the map; `engine.simulate()` and `/api/query` are not
touched.

| | CSV files, as traced | Iceberg, partitioned by reason |
|---|---|---|
| Rows read from returns | 600 M | 60 M |
| Bytes a row that cross | 150 | 8 (estimate) |
| Returns moved | 90 GB | 0.48 GB |
| Query total moved | 138.32 GB | 48.8 GB |
| Rows discarded at the engine | 540 M | 0 |
| Query time, at the twin's pace | 70.5 s | 27.6 s |
| Returns at rest | 90 GB | 18 GB (estimate) |
| Copied to a warehouse first | 0 GB | 0 GB |

- The rewrite reads 90 GB once at the CSV pace (43 s) and writes about 18 GB at
  an estimated 2 GB/s (9 s): 52 s. Each later query saves 42.9 s and 89.52 GB,
  so it is paid back after 1.21 queries, during the second run. The answer
  also gives the payback at 0.5, 1 and 4 GB/s; it is the second run at each.
- Scan times use the pace the default trace shows (48 GB in 8.4 s for the
  lake, 90 GB in 43 s for CSV). Every other step keeps its time. The join keeps
  its 13 s although it no longer filters 600 M rows, so the saving is
  understated, and by time the join is the longest step afterwards. By bytes
  the orders scan is what is left: 48 of 48.8 GB.
- The rewrite is a copy of one table inside the lake, shown as such, and the
  warehouse counter stays 0 in both modes. The old system keeps exporting CSV:
  one day's rows (about 548,000, estimate) are 0.08 GB to append.
- The map replaces the CSV block, in place, with the new table
  (`src-returns`, kind `lake`). The join and small-files panels price the CSV
  design and close while this trace shows.

Estimates, labelled in the answer and on the page with their values: 8 B a
row crossing (`order_id` only, the same figure the join panels use), 30 B a
row at rest in Parquet, the 2 GB/s write pace, and three years of daily
exports. Dynamic filtering on `order_id` is named as the next lever and not
modelled.

From the documentation, opened on 2026-12-19: Trino's `system.migrate` moves a
Hive table to Iceberg in place only when its files are Parquet, ORC or Avro
(Dell's build documents the same rule), so a CSV table has to be written
again, for example with `CREATE TABLE AS` and the `partitioning` property;
dynamic filtering skips data a join would discard. Dell's own material on
table maintenance was not read for this.

- https://trino.io/docs/current/connector/iceberg.html
- https://dell.starburst.io/latest/connector/iceberg.html
- https://trino.io/docs/current/sql/create-table-as.html
- https://trino.io/docs/current/admin/dynamic-filtering.html

## Key invariants (backend/tests/)

- Engine purity (AST-checked, `random` banned); the playback clock lives in
  `App.tsx`.
- Phase order `idle→parse→plan→pushdown→scan→join→result→done` never
  regresses.
- **Nothing is ever copied into a warehouse**: `copiedToWarehouseGb == 0` on
  every step and the ghost region is never lit, while 4,910 GB is
  demonstrably in scope and real rows move.
- **The ledger closes exactly**: per source, rows left + rows moved = rows at
  rest; on every step left + moved ≤ scope, with equality on the last.
- **A source without pushdown ships everything**: 0 rows left behind, whole
  rows moved; and every row the engine discards came from that source.
- **The no-pushdown scan is the unique longest stage** (`cycleCost`).
- **The join happens at the engine**: no source and no network lit; nothing
  new crosses the boundary.
- Nothing moves before the scan; pushdown is decided before any row is read;
  workers light as a set of four.
- Geometry (`test_anatomy.py`): every source strictly right of the network
  strip and every engine part strictly left; the coordinator left of the
  workers, off the scan path; workers identical; the object store directly
  under its table; the ghost warehouse on the engine's side.

## Honesty notes

- "90% faster time to insight" and "53% lower TCO" are from Starburst's March
  2024 launch post, with no published basis; Dell repeats "up to 90% faster".
  The Warp Speed and GPU figures are Dell's claims. None is reproduced here.
- Not published, and so not stated: minimum and maximum worker counts, the
  exact GA day in March 2024, per-version feature lists (release notes are
  behind a sign-in), and whether the agentic features and the Data Search
  Engine have shipped. Unity Catalog support in Dell's build could not be
  confirmed.

## Cross-references

- `DellExascale/` — the coordinator here resembles that twin's metadata
  server (plan once, then step out of the read path), with one difference
  stated in the trace: the result returns through the coordinator.
- `DellPowerScale/` — one of the storage options; data on OneFS can be
  queried in place over S3 or HDFS.
- `DellObjectScale/initial_spec.md` — the object store under the tables.
- `DellAIDataPlatform/initial_spec.md` — the retrieval side of the same
  platform (a question becoming a cited answer); this twin is the SQL side.
- `PhysicsData/` — the pipeline as a constraint simulator; its "up to 6x"
  toggle is the GPU claim listed in this twin's catalog.

## Sources

Carried in the anatomy's `sources`: Dell's AI Data Platform spec sheet and
documentation index, dell.starburst.io, Starburst's launch post, Dell's Warp
Speed and July 2026 blogs, Blocks & Files and TechTarget coverage, and the
Trino documentation for concepts, pushdown, the PostgreSQL and Iceberg
connectors and dynamic filtering.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
