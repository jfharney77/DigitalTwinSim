# TI-069 DellDataLakehouse: The network ledger stops at the engine's door, and the join then moves rows between workers, how many depending on the join plan
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The hero ledger counts bytes from sources to the engine: 138.32 GB. The join step says workers shuffle rows among themselves, and that traffic is never counted. Add it, with the choice between broadcasting the small side and repartitioning both.

## Current state
- `DellDataLakehouse/backend/app/engine.py` computes `moved_gb` per source; `movedToEngineGb` ends at 138.32.
- The `join` step's text says the workers exchange rows by join key. No field carries bytes or memory for it.
- README names dynamic filtering as not modelled; DCI-185 is about small files.

## Proposed design
- Pure module `exchange.py` with W = 4 workers:
  - repartition: bytes sent = `(W − 1)/W × (left + right)`;
  - broadcast: every worker receives the whole build side, memory per worker = build size.
- From the trace's own sizes: filtered orders 48 GB, filtered customers 0.32 GB, damaged returns 9 GB (60 M rows at 150 B).
- First join, orders with customers: repartition sends about 36 GB; broadcasting customers sends at most 1.3 GB and needs 0.32 GB a worker.
- Second join, with returns: show the same two options using an intermediate-size estimate (400 M rows).
- A panel with a per-join toggle, the two byte totals, and memory per worker against a stated limit; over the limit, broadcast is refused.
- A second ledger line, "moved between workers", that never changes the source ledger.
- The default trace stays byte-identical; the panel is separate.

## Implementation steps
1. Add `exchange.py`, deriving input sizes from `SOURCES`.
2. Route `GET /api/exchange`, panel by the join step, leveled explanation.
3. Read Trino's join-distribution documentation and match the property names.
4. Tests.

## Acceptance criteria
- Repartition bytes for the first join equal 0.75 × 48.32 GB.
- Broadcast memory per worker equals the build side for any W.
- With W = 1 both plans send 0.
- Broadcast beats repartition exactly when `W × build < (W − 1)/W × (probe + build)`.
- `movedToEngineGb` and `copiedToWarehouseGb` are unchanged.

## Sources to confirm
- Trino's cost-based join distribution and dynamic filtering behaviour: to be read.
- Intermediate row width, worker memory limit and column projection of the returns rows are estimates.
- The repartition fraction assumes rows start evenly spread across workers.

## Risks
- A real optimiser may reorder the joins (returns with orders first). Offer one order and say the engine chooses.
- Returns rows would be projected to fewer columns after the filter, shrinking 9 GB; state which width is used.
