# Which join plan runs (DCI-398)

The model behind `backend/app/joins.py` and `GET /api/joins`: the inputs, three
lemmas with proofs, the worked tables, and where they differ from the catalog
spec. Every number here is pinned in `backend/tests/test_joins.py` and
recomputed by `tools/lakehouse_join_tables.py`, which shares no code with the
backend and counts traffic worker pair by worker pair instead of using the
closed forms below.

Units: bytes as exact integers, 1 GB = 10^9 bytes, W = 4 workers (the engine's
`WORKER_COUNT`).

## Inputs

| Relation as it enters the join | Rows | Bytes per row | Size | From |
|---|---|---|---|---|
| Orders after pruning | 2,000 M | 24 | 48 GB | engine (`ORDERS`) |
| Customers after `region = 'EMEA'` | 8 M | 40 | 0.32 GB | engine (`CUSTOMERS`) |
| Returns after `reason = 'damaged'` | 60 M | 8 | 0.48 GB | rows from the engine; the width is an estimate (`order_id` only) |
| A joined row | | 32 | | estimate |

Join outputs come from the engine's own fractions. One order in five has an
EMEA customer (`CUSTOMERS.keep`), so orders + customers gives 400 M rows. A
damaged return is on exactly one order and the query keeps 3 of 36 months
(`ORDERS.keep`), so orders + returns gives 60 M / 12 = 5 M rows. Either order
ends on 5 M / 5 = 1 M rows, the trace's `ROWS_JOINED_M`.

Other estimates: 24 B of hash-table overhead per build row; a 64 GB heap, so
Trino's default `query.max-memory-per-node` of 30% is 19.2 GB; a spill fan-out
of 16; rows spread evenly over the workers before each join.

## What is Trino's and Dell's, and what is the twin's

Read on 2026-12-17 (Trino 484 documentation; Dell's Data Analytics Engine
documentation carries the same text for the first three):

- `join_reordering_strategy` is `AUTOMATIC` by default, and "if statistics are
  not available or a cost can not be computed for any other reason, the
  ELIMINATE_CROSS_JOINS strategy is used instead", which "otherwise maintains
  the original query order".
- `join_distribution_type` is `AUTOMATIC` by default, decided "for each join",
  and "defaults to hash distributed joins if no cost could be computed, such as
  if the tables do not have statistics".
- "By default, the replicated table size is capped to 100MB"
  (`join_max_broadcast_table_size`).
- In syntactic order the right-hand table of a join is the build side. With
  cost-based enumeration Trino "chooses which sides are probe and build".
- The Hive connector collects statistics when Trino writes the data; `ANALYZE`
  is "needed when other systems manipulate the data without Trino".
- Spill is off by default (`spill-enabled = false`) and a query over
  `query_max_memory_per_node` is killed. With spill on, a join's build table is
  split into `task.concurrency` partitions and the peak falls to the largest
  one. That is one level, and the page calls the feature legacy.

The twin's own choices, none of them Trino's: the cost is bytes on the wire
alone (Trino's also weighs CPU and memory); the cap is compared with the build
side's rows times width; a join in the written order is costed on its own, so
orders + customers may still broadcast when only `returns` lacks statistics;
both hash tables of a plan are counted as held at once; the multi-pass spill
count is the textbook Grace hash join's. "No statistics on the CSV table" is a
scenario (another system wrote the files and nobody ran `ANALYZE`), not a
property of CSV.

## Lemma 1: when a broadcast sends less

A partitioned join re-deals both inputs by join key. A row already on one of W
workers belongs on another with probability (W − 1)/W, so the wire carries
(W − 1)/W · (|R| + |S|). A broadcast copies the build side S to the W − 1
workers that do not hold each piece: (W − 1) · |S|.

(W − 1)|S| < (W − 1)/W · (|R| + |S|)
⟺ W|S| < |R| + |S| (divide by (W − 1)/W > 0)
⟺ |S| < |R| / (W − 1).

With W = 4 and |R| = 48 GB the break-even build side is 16 GB, 33 times the
0.48 GB of returns. At exactly 16 GB both send 48 GB. ∎

## Lemma 2: the smaller first output

Let R join A with output I_A and join B with output I_B, |I_A| ≤ |I_B| in rows
and bytes, with the same distribution and the same build sides in both orders.

- Probe rows are |R| + |I| for the first join's output I, so the order that
  joins A first probes |I_B| − |I_A| fewer rows.
- With both joins partitioned, each order moves R, A and B once and its own
  intermediate once: (W − 1)/W · (|R| + |A| + |B| + |I|). The difference
  between the orders is exactly (W − 1)/W · (|I_B| − |I_A|) ≥ 0.

Here |I| falls from 12.8 GB to 0.16 GB, 80 times, and the all-partitioned plans
differ by 0.75 · (12.8 − 0.16) = 9.48 GB. ∎

The lemma compares like with like. It does not say order beats distribution:
P1 with both joins broadcast sends 2.4 GB, less than P2 partitioned (36.72 GB).
And once the cost-based planner may swap build sides, P2's second join builds
on the 0.16 GB intermediate, not on customers.

## Lemma 3: spill passes of a Grace hash join

A build table of B bytes on a worker with M bytes for it is split by hash into
k pieces per pass. After p passes a piece is B/k^p with no skew, and the join
can run piece by piece once B/k^p ≤ M. The least such p is

p = 0 if B ≤ M, else ⌈log_k(B/M)⌉,

computed in integers as the least p with B ≤ M·k^p. Each pass writes and reads
back both inputs once: 2·p·(|R| + |S|) bytes of local disk traffic. Trino's
documented spill is the case p ≤ 1 with k = `task.concurrency`; a plan that
needs p = 2 runs out of memory there even with spill on. ∎

Skew: a partitioned join's hottest worker holds a share s of the build table,
1/W ≤ s ≤ 1. The model takes s = 1/W unless told otherwise; s changes memory
and nothing on the wire.

## The eight plans

P1 is the written order, (orders + customers) then returns. P2 is
(orders + returns) then customers.

| Plan | Join 1, join 2 | Intermediate | On the wire | Hash table per worker | Probe rows |
|---|---|---|---|---|---|
| P1 | partitioned, partitioned | 400 M rows, 12.8 GB | 36.24 + 9.96 = **46.2 GB** | 0.128 + 0.48 GB | 2,400 M |
| P1 | partitioned, broadcast | 400 M | 36.24 + 1.44 = 37.68 GB | 0.128 + 1.92 GB | 2,400 M |
| P1 | broadcast, partitioned | 400 M | 0.96 + 9.96 = **10.92 GB** | 0.512 + 0.48 GB | 2,400 M |
| P1 | broadcast, broadcast | 400 M | 0.96 + 1.44 = 2.4 GB | 0.512 + 1.92 GB | 2,400 M |
| P2 | partitioned, partitioned | 5 M rows, 0.16 GB | 36.36 + 0.36 = **36.72 GB** | 0.48 + 0.07 GB | 2,008 M |
| P2 | partitioned, broadcast | 5 M | 36.36 + 0.48 = 36.84 GB | 0.48 + 0.28 GB | 2,008 M |
| P2 | broadcast, partitioned | 5 M | 1.44 + 0.36 = **1.8 GB** | 1.92 + 0.07 GB | 2,008 M |
| P2 | broadcast, broadcast | 5 M | 1.44 + 0.48 = 1.92 GB | 1.92 + 0.28 GB | 2,008 M |

Customers (320 MB), returns (480 MB) and P2's intermediate (160 MB) are all
over the 100 MB cap, so under defaults only the two all-partitioned plans are
allowed and the 48 GB of orders is re-dealt in both.

## What is chosen

| Statistics on returns | Broadcast cap | Memory per worker | Runs | On the wire | Full knowledge would pick |
|---|---|---|---|---|---|
| no | 100 MB | 19.2 GB | P1 partitioned, partitioned | 46.2 GB | P2 partitioned, partitioned, 36.72 GB |
| yes | 100 MB | 19.2 GB | P2 partitioned, partitioned | 36.72 GB | the same |
| no | 2 GB | 19.2 GB | P1 broadcast, partitioned | 10.92 GB | P2 broadcast, partitioned, 1.8 GB |
| yes | 2 GB | 19.2 GB | P2 broadcast, partitioned | 1.8 GB | the same |
| yes | 2 GB | 1 GB | P1 broadcast, partitioned | 10.92 GB | the same: the 1.92 GB table does not fit |
| yes | any | 0.25 GB | nothing fits; P2 partitioned needs least (0.55 GB) | 36.72 GB | one spill pass on the returns table |

The broadcast of returns holds 60 M × 32 B = 1.92 GB on every worker. One
worker's 19.2 GB holds 600 M such rows, ten times today's.

## Where this differs from the catalog spec

| Spec | Built | Why |
|---|---|---|
| P2 broadcast, broadcast sends 1.44 + 0.96 = 2.4 GB | 1.44 + 0.48 = 1.92 GB | The spec broadcasts customers (0.32 GB). The build side is the smaller input, and after orders + returns that is the 0.16 GB intermediate. |
| P2's second join costs 0.12 + 0.24 GB partitioned | 0.36 GB | Same total; the build side is the intermediate. |
| Without statistics every join is partitioned | Each join is costed on its own | Trino decides the distribution "for each join". It changes nothing at the 100 MB cap. At a 2 GB cap with no statistics on returns, P1 broadcasts customers and sends 10.92 GB, not 46.2. |
| The CSV table has no statistics | A scenario switch | `ANALYZE` on a Hive table can supply them without rewriting it. |
| Grace spill passes as Trino's behaviour | Textbook figure, labelled | Trino documents one level of spill, off by default. |
| New fields on the trace's join step | Served by `/api/joins` only | `/api/query` stays byte-identical; the map reads the plan from the new route. |
| `peak_mem_per_worker` not defined | The sum of the two hash tables | Both are held while rows stream through. |
| Probe rows for P2 not stated | 2,008 M | Customers (8 M) probe the intermediate. |
