# TI-138 DellPowerScaleMetadataIQ: 1.61 billion documents on the example's 8 shards is about 200 million per shard, so the index host is a sizing job, not a 20 GB virtual machine
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin shows the first build shipping every entry and says the paper's 20 GB
is not a sizing rule. It does not say what is. Add a planner for disk, shards
and hosts, and show that the shard count is chosen before the first document.

## Current state
- `DellPowerScaleMetadataIQ/backend/app/engine.py`: 1,610 million entries
  across three clusters, `BATCH_ENTRIES` 2,048, 786,135 batches.
- `catalog.py` (option `elasticsearch`): the paper's example creates 8 shards
  and recommends "20 GB or more of disk".
- No code computes index size. 20 GB over 1.61 billion documents would be
  about 12 bytes each.

## Proposed design
- A pure `sizing.py`, `GET /api/sizing`, and a panel on `#usecases`.
- Inputs: documents (default from the trace), bytes per indexed document
  (assumed 500, range 200 to 1,500), replicas (0 or 1), target shard size
  (assumed 50 GB), disk headroom (assumed 25 % free).
- Outputs: primary data, total disk with replicas and headroom, primary shards
  needed, documents per shard at 8 and at the computed count.
- At the defaults: 1.61e9 x 500 B = 805 GB primary; 101 GB and 201 million
  documents per shard at 8 shards; 17 shards at 50 GB; about 2.1 TB of disk
  with one replica and headroom. All estimates.
- A hard-limit row: Lucene caps one shard at about 2.1 billion documents, so a
  single shard would be at 75 % of the cap on day one.
- A rebuild row: changing shard count means reindexing; if the index is
  rebuilt from the clusters instead, the trace's 310-minute baseline applies.

## Implementation steps
1. Write `sizing.py` with the identities tested.
2. Add the endpoint through `apiFetch` and the panel with the sliders.
3. Link it from the catalog entry and the baseline step's text.
4. Record each assumption with units in the README.

## Acceptance criteria
- Disk equals primary x (1 + replicas) / (1 - headroom).
- Shards equal the ceiling of primary / target size.
- The default document count is read from the engine's cluster list, not
  typed again.
- A range of bytes per document is shown, not only the midpoint.
- `GET /api/index` is byte-identical to today.

## Sources to confirm
- Elastic's shard sizing guidance and the per-shard document limit (recalled
  as 10 to 50 GB and 2,147,483,519).
- Any Dell sizing figure for MetadataIQ documents or hosts; it would replace
  the 500-byte assumption.
- Bytes per document is the weakest number and should be measured from a small
  real index if anyone has one.

## Risks
- The 310-minute figure is illustrative and assumes the index host keeps up;
  an undersized host would slow it, which this planner does not model.
- Do not present the outputs as a Dell recommendation.
