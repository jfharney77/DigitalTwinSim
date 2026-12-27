# DCI-398 Where DellDataLakehouse's join happens, and in what order: without statistics on the CSV table the planner keeps the written order and builds a 400 M-row intermediate, while joining the 60 M damaged returns to orders first leaves 5 M; with Trino's 100 MB broadcast cap both plans shuffle the 48 GB orders table (46.2 against 36.7 GB on the wire), and lifting the cap to 2 GB for this query cuts the traffic to about 1.8 GB at 1.92 GB of hash table per worker (row widths and hash overhead are estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 600k tokens)
- **Added:** 2026-12-17

## Summary

`DellDataLakehouse` follows one federated query across three sources and
keeps a byte ledger at the network boundary. It then says "the join still
happens somewhere" and draws it as worker memory with no source lit, but it
does not model **which join plan** runs, and the plan decides most of what
happens after the scans: how many rows the intermediate result holds, how
many bytes cross between workers, and how much memory each worker needs.

This item adds a join planner model to the twin: an enumeration of join
orders and distributions (broadcast or partitioned) with a cost in network
bytes, probe rows and per-worker hash-table memory, a spill rule when a
build side does not fit, and the part a federated engine adds: **what the
planner can know**. The CSV table has no statistics, so the cost-based
search cannot run, and Trino's documentation says the engine then falls
back to the `ELIMINATE_CROSS_JOINS` strategy, which keeps the order the
query was written in when it has no cross join.

The worked case uses the twin's own trace numbers. Row widths after
projection and the hash-table overhead per row are estimates, flagged.

## What the twin's numbers give (worked out, to be pinned by tests)

Inputs from `engine.py` on `5f368ec` (W = 4 workers):

| Input | Rows | Bytes per row on the wire | Size |
|---|---|---|---|
| Orders after pruning (3 of 36 partitions) | 2,000 M | 24 (engine) | 48 GB |
| Customers after `region = 'EMEA'` | 8 M | 40 (engine) | 0.32 GB |
| Returns after the engine's `reason = 'damaged'` filter | 60 M | 8 (estimate: `order_id` only) | 0.48 GB |

Join selectivities from the engine's own comment on `ROWS_JOINED_M`:
1/12 of damaged returns are on last-quarter orders, 1/5 of those are EMEA,
so the three-way join yields 1 M rows. Orders ⋈ customers keeps 1/5 of
orders: 400 M rows. Intermediate rows are taken at 32 B (estimate).

**Plan P1, as written** (`(orders ⋈ customers) ⋈ returns`, what the
planner keeps without statistics): intermediate 400 M rows, 12.8 GB.
**Plan P2, most selective first** (`(orders ⋈ returns) ⋈ customers`):
intermediate 5 M rows, 0.16 GB.

Network bytes between workers, with f = (W − 1)/W = 0.75 for a
repartition and (W − 1)·|build| for a broadcast:

| Plan | Distribution | Bytes on the wire |
|---|---|---|
| P1 | partitioned, partitioned (forced by the 100 MB cap) | 36 + 0.24 + 9.6 + 0.36 = **46.2 GB** |
| P1 | broadcast, broadcast | 0.96 + 1.44 = 2.4 GB |
| P2 | partitioned, partitioned (forced by the 100 MB cap) | 36 + 0.36 + 0.12 + 0.24 = **36.7 GB** |
| P2 | broadcast returns, partitioned customers | 1.44 + 0.36 = **1.8 GB** |
| P2 | broadcast, broadcast | 1.44 + 0.96 = 2.4 GB |

Trino's default `join_max_broadcast_table_size` is 100 MB (Trino's
cost-based optimizations page), and both small sides here exceed it
(customers 0.32 GB, returns 0.48 GB), so under defaults every join is
partitioned and the 48 GB orders side is reshuffled whichever order is
chosen. Raising the cap to 2 GB for this query lets P2 broadcast the
returns: the orders rows never move again.

Memory per worker for the build side, at 24 B of hash-table overhead per
row (estimate): broadcasting returns costs 60 M × 32 B = **1.92 GB on every
worker**; partitioning costs 0.48 GB. The broadcast stays the right choice
while the build fits the per-node query memory M. With M = 19.2 GB (an
estimate: 30 % of a 64 GB heap) the broadcast of returns stops fitting at
600 M kept rows, ten times today's.

Two general results the spec proves and the tests check:

- **Broadcast beats partitioned on the wire iff** (W − 1)·|S| <
  ((W − 1)/W)·(|R| + |S|), which reduces to W·|S| < |R| + |S|, i.e.
  **|S| < |R| / (W − 1)**. With W = 4 and |R| = 48 GB the break-even build
  is 16 GB; returns (0.48 GB) is 33 times under it.
- **Order matters more than distribution when an intermediate is large.**
  For a left-deep plan the probe work is Σ |probe side| over joins, and
  the shuffle of a repartitioned intermediate is f·|I|; choosing the join
  with the smaller output first minimises |I| whenever both joins share
  the large side. Here |I| drops from 12.8 GB to 0.16 GB (80×).

## Motivation

- The twin's honest-cost list ends at "the join still happens somewhere".
  Where and how is the second-largest cost after the CSV scan, and the
  twin is the right place to teach it because it already has every row
  count.
- It ties the CSV table's two costs together: it ships every byte (the
  current lesson) and it blinds the planner (no statistics, so no
  reordering). DCI-304 (rewrite the table as Iceberg) then fixes both, and
  this model shows the second gain, which DCI-304 does not.
- A real planner question with real defaults (the 100 MB cap, the fallback
  strategy) is better teaching than a made-up one.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellDataLakehouse/backend/app/engine.py`: `SQL` (three-way join),
  `Source` dataclass, `ORDERS`, `CUSTOMERS`, `RETURNS`, `SPLIT_MB = 64`,
  `WORKER_COUNT = 4`, `ROWS_JOINED_M = 1` with the selectivity comment,
  `ledger()`. The docstring names dynamic filtering and says it is not
  modelled. No join order, distribution, memory or spill model.
- The trace's join step lights the workers only; `rows_joined_m` jumps to
  1.
- `frontend/src/components/QueryPathView.tsx`: no join drawing beyond the
  workers.
- Catalog items on this twin: DCI-185 (Iceberg compaction), DCI-304
  (rewrite the CSV table), DCI-396 (pipes as wide as the bytes). None
  models the join.

## Proposed design

### Data model

```python
@dataclass(frozen=True)
class Relation:            # what reaches the engine from one source
    id: str
    rows: int              # after source pushdown and engine filters
    wire_bytes: int        # bytes per row after projection
    has_stats: bool        # connector provides table statistics

@dataclass(frozen=True)
class JoinEdge:
    left: str; right: str
    keep: Fraction         # output rows / probe rows, from engine comments

@dataclass(frozen=True)
class Step:                # one join in a left-deep plan
    build: str; probe: str
    distribution: Literal["broadcast", "partitioned"]
    out_rows: int; net_bytes: int; build_bytes_per_worker: int
    spill_passes: int

@dataclass(frozen=True)
class Plan:
    order: tuple[str, ...]; steps: tuple[Step, ...]
    net_bytes: int; probe_rows: int; peak_mem_per_worker: int
    chosen_by: Literal["cost", "syntactic"]
```

### Algorithm

1. **Enumerate** left-deep orders over the three relations that avoid a
   cross join (orders must join first with one of the two others), and for
   each join both distributions: 2 orders × 4 distribution pairs = 8 plans.
   Build side = the smaller input (Trino's rule when it can estimate).
2. **Cost** each plan: network bytes as above; probe rows Σ; per-worker
   build memory (broadcast: |S|·(w + h); partitioned: |S|·(w + h)/W with an
   optional skew factor s ≥ 1/W for the hottest key share); spill passes
   p = ⌈log_k(build/M)⌉ for a Grace hash join with fan-out k when the build
   exceeds M, adding 2·p·(|R| + |S|) bytes of local I/O.
3. **Constrain**: broadcast only if |S| ≤ the broadcast cap; mark any plan
   whose build exceeds M as spilling.
4. **Choose** with the planner's knowledge: if every relation has
   statistics, the minimum-cost plan; if any lacks them, the written order
   (ELIMINATE_CROSS_JOINS) with partitioned joins. The twin reports both
   "what ran" and "what full knowledge would choose", and the gap.
5. **Explain**: a ledger row per step, so the frontend can show which
   worker memory holds what and which bytes crossed.

### Proofs and checks (in `spec_join.md`)

- Lemma 1: the broadcast/partitioned break-even |S| < |R|/(W − 1).
- Lemma 2: in a three-relation star with a shared large side, the order
  with the smaller first output minimises both probe rows and the
  intermediate shuffle.
- Lemma 3: spill passes of a Grace hash join with fan-out k and memory M.
- An independent `tools/lakehouse_join_tables.py` recomputes every table in
  this spec with exact integer arithmetic (bytes, not floats).

### Twin changes

- New pure module `backend/app/joins.py` (enumerate, cost, choose).
- Opt-in scenario switches: `stats = {"returns": False}` (default, today's
  reality), `broadcast_cap_mb = 100` (Trino's default), `per_node_memory_gb`
  (estimate). Defaults keep today's trace and goldens byte-identical: the
  existing join step gains new fields only.
- New state fields on the join step: `joinOrder`, `joinDistribution`,
  `shuffledGb`, `intermediateRowsM`, `buildGbPerWorker`, `spillPasses`.
- `/api/joins` returns the eight-plan table for the compare view.
- Frontend: the join step draws the build side as a block in each worker
  sized by `buildGbPerWorker`, and a worker-to-worker shuffle arc sized by
  `shuffledGb`; a small table under the map lists the eight plans with the
  one that ran and the one full knowledge would pick.

## Implementation steps

1. Read Trino's cost-based optimizations page (strategies, the 100 MB cap,
   the fallback when statistics are missing) and the Hive connector's
   `ANALYZE` page, and record what Starburst's distribution changes, if
   anything, in `VERIFICATION.md`.
2. Write `spec_join.md` with Lemmas 1 to 3 and the worked tables, and the
   independent table tool.
3. Write `joins.py` with tests pinning: intermediates 400 M and 5 M rows;
   46.2 / 2.4 / 36.72 / 1.8 / 2.4 GB on the wire; 1.92 and 0.48 GB build
   per worker; the 16 GB break-even; 600 M rows as the broadcast limit at
   19.2 GB; P1 chosen without statistics, P2 with them.
4. Thread the opt-in switches into `engine.py` without changing the
   default trace; regenerate nothing in `golden.json`.
5. Add `/api/joins`, the frontend build blocks and shuffle arc, and the
   plan table; README section "Where the join happens".

## Acceptance criteria

- Every number in the worked tables is pinned by a test and reproduced by
  the independent tool.
- With default settings the trace and `golden.json` are unchanged apart
  from the new join-step fields.
- With `stats = {"returns": True}` and `broadcast_cap_mb = 2000` the twin
  chooses P2 with a broadcast of returns and reports about 1.8 GB on the
  wire.
- Every estimate (row widths after projection, hash overhead, per-node
  memory) is flagged in the constants and in the UI text.

## Effort estimate

XL, Deep reasoning (~300k to 600k tokens). The arithmetic is short, but
getting the planner's behaviour right needs careful reading of Trino's
documentation (what is chosen without statistics, which side builds, how
the cap applies), three proofs written out and checked against an
independent tool, and threading a new model through a twin whose goldens
must not move. The spill and skew terms need their own derivation.

## Risks

- Starburst's planner may differ from open-source Trino's defaults
  (broadcast cap, fallback); the spec must cite which one it models.
- Trino's dynamic filtering would shrink the orders scan once the returns
  build is known; it is named and not modelled in the twin today, and this
  item keeps it out of scope so the tables stay checkable. A follow-up
  could add it.
- The trace draws the three scans one after another while a real engine
  pipelines scans and joins; the join model costs bytes and memory, not
  time, to avoid inventing a timing model.
- The selectivities come from the engine's own illustrative comment;
  if those change, every table here changes with them.

## Status history

- 2026-12-17: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Engine figures read on `5f368ec`; Trino's cost-based
  optimizations page read 2026-12-17 (strategies, 100 MB default cap, the
  fallback without statistics); tables computed by script.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
